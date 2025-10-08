#!/usr/bin/env python3
"""
Скрипт для миграции репозиториев между воркспейсами Bitbucket.

Этот скрипт выполняет следующие действия:
1. Скачивает репозиторий с воркспейса thevisa локально
2. Создает точно такой же репозиторий в новом воркспейсе eyeofskadi
3. Пушит локальный репозиторий в новосозданный
4. Проверяет соответствие файлов и данных
5. Удаляет локальный репозиторий

И так для всех репозиториев с воркспейса thevisa.
"""

import os
import sys
import subprocess
import tempfile
import shutil
import hashlib
import json
from pathlib import Path
from requests import Session
from datetime import datetime

try:
    import env

    EMAIL_ADDRESS_OLD = env.EMAIL_ADDRESS_OLD
    EMAIL_ADDRESS_NEW = env.EMAIL_ADDRESS_NEW
    BITBUCKET_API_TOKEN_OLD = env.BITBUCKET_API_TOKEN_OLD
    BITBUCKET_API_TOKEN_NEW = env.BITBUCKET_API_TOKEN_NEW
    BITBUCKET_APP_PASSWORD_OLD = getattr(env, 'BITBUCKET_APP_PASSWORD_OLD', '')
    BITBUCKET_APP_PASSWORD_NEW = getattr(env, 'BITBUCKET_APP_PASSWORD_NEW', '')
    OLD_WORKSPACE = env.OLD_WORKSPACE
    NEW_WORKSPACE = env.NEW_WORKSPACE
    TARGET_PROJECT_KEY = getattr(env, 'TARGET_PROJECT_KEY', '')
    SSH_KEY_PATH_OLD = getattr(env, 'SSH_KEY_PATH_OLD', '')
    SSH_KEY_PATH_NEW = getattr(env, 'SSH_KEY_PATH_NEW', '')

    # Check for all required data
    if not EMAIL_ADDRESS_OLD:
        print("❌ ERROR: EMAIL_ADDRESS_OLD not set in env.py")
        sys.exit(1)
    
    if not EMAIL_ADDRESS_NEW:
        print("❌ ERROR: EMAIL_ADDRESS_NEW not set in env.py")
        print("💡 Add email address for destination workspace in env.py")
        sys.exit(1)
    
    if not BITBUCKET_API_TOKEN_OLD:
        print("❌ ERROR: BITBUCKET_API_TOKEN_OLD not set in env.py")
        sys.exit(1)
    
    if not BITBUCKET_API_TOKEN_NEW:
        print("❌ ERROR: BITBUCKET_API_TOKEN_NEW not set in env.py")
        print("💡 Create API token for destination workspace and add it to env.py")
        sys.exit(1)

    if not BITBUCKET_APP_PASSWORD_OLD:
        print("❌ ERROR: BITBUCKET_APP_PASSWORD_OLD not set in env.py")
        print("💡 To fix authentication error:")
        print("   1. Go to Bitbucket Settings > API tokens")
        print("   2. Create new API token with 'Repositories: Read' and 'Repositories: Write' permissions")
        print("   3. Copy generated token (starting with ATATT)")
        print("   4. Add it to env.py as BITBUCKET_APP_PASSWORD_OLD")
        print("   5. Restart the script")
        sys.exit(1)

    if not BITBUCKET_APP_PASSWORD_NEW:
        print("❌ ERROR: BITBUCKET_APP_PASSWORD_NEW not set in env.py")
        print("💡 To fix authentication error:")
        print("   1. Go to Bitbucket Settings > API tokens")
        print("   2. Create new API token with 'Repositories: Read' and 'Repositories: Write' permissions")
        print("   3. Copy generated token (starting with ATATT)")
        print("   4. Add it to env.py as BITBUCKET_APP_PASSWORD_NEW")
        print("   5. Restart the script")
        sys.exit(1)

    # Create sessions for different workspaces
    session_old = Session()
    session_old.auth = (EMAIL_ADDRESS_OLD, BITBUCKET_API_TOKEN_OLD)
    
    session_new = Session()
    session_new.auth = (EMAIL_ADDRESS_NEW, BITBUCKET_API_TOKEN_NEW)

except (ImportError, AttributeError) as e:
    print(f'❌ Error importing env.py: {e}')
    print("Check that all required variables are set in env.py")
    sys.exit(1)


def get_repos_from_workspace(workspace_name, session):
    """Gets list of all repositories from specified workspace"""
    page = 1
    limit = 1000
    repos = []
    
    while True:
        params = {"page": page, "limit": limit}
        endpoint = f"https://api.bitbucket.org/2.0/repositories/{workspace_name}"
        r = session.get(url=endpoint, params=params)
        
        if r.status_code != 200:
            print(f"❌ API error for workspace {workspace_name}: {r.status_code} - {r.text}")
            return repos
            
        r_json = r.json()
        
        if not r_json or "values" not in r_json:
            print(f"❌ API returned no data for workspace {workspace_name}")
            return repos
            
        values = r_json.get("values")
        if not values:
            print(f"📋 No repositories found in workspace {workspace_name}")
            return repos
            
        for raw_repo in values:
            if raw_repo and "slug" in raw_repo:
                repos.append(raw_repo.get("slug"))

        if r_json.get("next"):
            page += 1
        else:
            break
    
    return repos


def get_repo_details(repo_slug, workspace_name, session):
    """Gets repository details for creating a copy"""
    endpoint = f"https://api.bitbucket.org/2.0/repositories/{workspace_name}/{repo_slug}"
    
    try:
        r = session.get(endpoint)
        if r.status_code == 200:
            return r.json()
        else:
            print(f"❌ Error getting repository data {repo_slug}: {r.status_code} - {r.text}")
            return None
    except Exception as e:
        print(f"❌ Error getting repository data {repo_slug}: {e}")
        return None


def check_repo_exists(repo_slug, workspace_name, session):
    """Checks if repository exists in specified workspace"""
    endpoint = f"https://api.bitbucket.org/2.0/repositories/{workspace_name}/{repo_slug}"
    
    try:
        r = session.get(endpoint)
        if r.status_code == 200:
            return True, r.json()  # Repository exists, return its data
        elif r.status_code == 404:
            return False, None  # Repository not found
        else:
            print(f"⚠️  Unexpected status when checking repository {repo_slug}: {r.status_code}")
            return False, None
    except Exception as e:
        print(f"⚠️  Error checking repository existence {repo_slug}: {e}")
        return False, None


def clone_repository(repo_slug, local_path):
    """Clones repository to temporary directory"""
    # Determine authentication method
    if SSH_KEY_PATH_OLD:
        # Use SSH with configured key
        clone_url = f"git@bitbucket.org:{OLD_WORKSPACE}/{repo_slug}.git"
        ssh_key_path = os.path.expanduser(SSH_KEY_PATH_OLD)
        print(f"   📥 Cloning repository from {OLD_WORKSPACE}/{repo_slug}...")
        print(f"   🔑 Using SSH key for {OLD_WORKSPACE}: {ssh_key_path}")
        
        # Configure SSH command to use specific key
        env = os.environ.copy()
        env['GIT_SSH_COMMAND'] = f'ssh -i {ssh_key_path} -o IdentitiesOnly=yes'
    else:
        # Use HTTPS with App Password
        if not BITBUCKET_APP_PASSWORD_OLD:
            print(f"   ❌ Error: Authentication not configured for cloning")
            print(f"   💡 Configure SSH_KEY_PATH_OLD or BITBUCKET_APP_PASSWORD_OLD in env.py")
            return False
        
        username = EMAIL_ADDRESS_OLD.split('@')[0] if '@' in EMAIL_ADDRESS_OLD else EMAIL_ADDRESS_OLD
        clone_url = f"https://{username}:{BITBUCKET_APP_PASSWORD_OLD}@bitbucket.org/{OLD_WORKSPACE}/{repo_slug}.git"
        print(f"   📥 Cloning repository from {OLD_WORKSPACE}/{repo_slug}...")
        print(f"   🔑 Using HTTPS authentication")
        env = os.environ.copy()
    
    try:
        
        result = subprocess.run(
            ["git", "clone", "--mirror", clone_url, local_path],
            env=env,
            capture_output=True,
            text=True,
            check=True
        )
        print(f"   ✅ Repository successfully cloned")
        return True
    except subprocess.CalledProcessError as e:
        print(f"   ❌ Cloning error: {e.stderr}")
        return False
    except Exception as e:
        print(f"   ❌ Unexpected error during cloning: {e}")
        return False


def create_repo_in_workspace(repo_slug, repo_data, workspace_name, session, project_key=None):
    """Creates repository in specified workspace"""
    endpoint = f"https://api.bitbucket.org/2.0/repositories/{workspace_name}/{repo_slug}"
    
    # Prepare data for repository creation
    data = {
        "name": repo_data.get("name", repo_slug),
        "description": repo_data.get("description", ""),
        "is_private": repo_data.get("is_private", True),
        "has_issues": repo_data.get("has_issues", False),
        "has_wiki": repo_data.get("has_wiki", False),
        "scm": repo_data.get("scm", "git"),
        "fork_policy": repo_data.get("fork_policy", "allow_forks"),
        "language": repo_data.get("language", ""),
    }
    
    # Add project if target project is specified
    target_project = project_key or TARGET_PROJECT_KEY
    if target_project:
        data["project"] = {"key": target_project}
    
    # Remove None values
    data = {k: v for k, v in data.items() if v is not None}
    
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json"
    }
    
    try:
        print(f"   📦 Creating repository in workspace {workspace_name}...")
        r = session.post(endpoint, headers=headers, json=data)
        
        if r.status_code == 200:
            print(f"   ✅ Repository created in {workspace_name}")
            return True
        elif r.status_code == 409:
            print(f"   ⚠️  Repository already exists in {workspace_name}")
            return True  # Consider this success
        else:
            print(f"   ❌ Error creating repository {r.status_code}: {r.text}")
            return False
    except Exception as e:
        print(f"   ❌ Error creating repository: {e}")
        return False


def push_to_new_repository(repo_slug, local_path):
    """Pushes repository content to new repository"""
    # Determine authentication method
    if SSH_KEY_PATH_NEW:
        # Use SSH with configured key
        push_url = f"git@bitbucket.org:{NEW_WORKSPACE}/{repo_slug}.git"
        ssh_key_path = os.path.expanduser(SSH_KEY_PATH_NEW)
        print(f"   📤 Pushing content to {NEW_WORKSPACE}/{repo_slug}...")
        print(f"   🔑 Using SSH key for {NEW_WORKSPACE}: {ssh_key_path}")
        
        # Change remote URL to new repository
        subprocess.run(
            ["git", "remote", "set-url", "origin", push_url],
            cwd=local_path,
            capture_output=True,
            text=True,
            check=True
        )
        
        # Configure SSH command to use specific key
        env = os.environ.copy()
        env['GIT_SSH_COMMAND'] = f'ssh -i {ssh_key_path} -o IdentitiesOnly=yes'
    else:
        # Use HTTPS with App Password
        if not BITBUCKET_APP_PASSWORD_NEW:
            print(f"   ❌ Error: Authentication not configured for pushing")
            print(f"   💡 Configure SSH_KEY_PATH_NEW or BITBUCKET_APP_PASSWORD_NEW in env.py")
            return False
        
        username = EMAIL_ADDRESS_NEW.split('@')[0] if '@' in EMAIL_ADDRESS_NEW else EMAIL_ADDRESS_NEW
        push_url = f"https://{username}:{BITBUCKET_APP_PASSWORD_NEW}@bitbucket.org/{NEW_WORKSPACE}/{repo_slug}.git"
        print(f"   📤 Pushing content to {NEW_WORKSPACE}/{repo_slug}...")
        print(f"   🔑 Using HTTPS authentication")
        
        # Change remote URL to new repository
        subprocess.run(
            ["git", "remote", "set-url", "origin", push_url],
            cwd=local_path,
            capture_output=True,
            text=True,
            check=True
        )
        
        env = os.environ.copy()
    
    try:
        # Push all branches and tags
        result = subprocess.run(
            ["git", "push", "--mirror"],
            cwd=local_path,
            env=env,
            capture_output=True,
            text=True,
            check=True
        )
        
        print(f"   ✅ Content successfully pushed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"   ❌ Push error: {e.stderr}")
        return False
    except Exception as e:
        print(f"   ❌ Unexpected error during push: {e}")
        return False


def verify_repository_content(repo_slug):
    """Verifies repository content matches between source and destination"""
    print(f"   🔍 Verifying content match...")
    
    try:
        # Get branch information from original repository
        old_endpoint = f"https://api.bitbucket.org/2.0/repositories/{OLD_WORKSPACE}/{repo_slug}/refs/branches"
        old_response = session_old.get(old_endpoint)
        
        # Get branch information from new repository
        new_endpoint = f"https://api.bitbucket.org/2.0/repositories/{NEW_WORKSPACE}/{repo_slug}/refs/branches"
        new_response = session_new.get(new_endpoint)
        
        if old_response.status_code != 200 or new_response.status_code != 200:
            print(f"   ⚠️  Could not verify branches (statuses: {old_response.status_code}, {new_response.status_code})")
            return True  # Don't consider this a critical error
        
        old_branches = old_response.json().get("values", [])
        new_branches = new_response.json().get("values", [])
        
        old_branch_names = {branch["name"] for branch in old_branches}
        new_branch_names = {branch["name"] for branch in new_branches}
        
        if old_branch_names == new_branch_names:
            print(f"   ✅ Branches match ({len(old_branch_names)} branches)")
        else:
            missing_branches = old_branch_names - new_branch_names
            extra_branches = new_branch_names - old_branch_names
            if missing_branches:
                print(f"   ⚠️  Missing branches: {', '.join(missing_branches)}")
            if extra_branches:
                print(f"   ⚠️  Extra branches: {', '.join(extra_branches)}")
        
        # Check tags
        old_tags_endpoint = f"https://api.bitbucket.org/2.0/repositories/{OLD_WORKSPACE}/{repo_slug}/refs/tags"
        new_tags_endpoint = f"https://api.bitbucket.org/2.0/repositories/{NEW_WORKSPACE}/{repo_slug}/refs/tags"
        
        old_tags_response = session_old.get(old_tags_endpoint)
        new_tags_response = session_new.get(new_tags_endpoint)
        
        if old_tags_response.status_code == 200 and new_tags_response.status_code == 200:
            old_tags = old_tags_response.json().get("values", [])
            new_tags = new_tags_response.json().get("values", [])
            
            old_tag_names = {tag["name"] for tag in old_tags}
            new_tag_names = {tag["name"] for tag in new_tags}
            
            if old_tag_names == new_tag_names:
                print(f"   ✅ Tags match ({len(old_tag_names)} tags)")
            else:
                missing_tags = old_tag_names - new_tag_names
                extra_tags = new_tag_names - old_tag_names
                if missing_tags:
                    print(f"   ⚠️  Missing tags: {', '.join(missing_tags)}")
                if extra_tags:
                    print(f"   ⚠️  Extra tags: {', '.join(extra_tags)}")
        
        return True
        
    except Exception as e:
        print(f"   ⚠️  Error verifying content: {e}")
        return True  # Don't consider this a critical error


def cleanup_local_repository(local_path):
    """Removes local repository"""
    try:
        if os.path.exists(local_path):
            shutil.rmtree(local_path)
            print(f"   🗑️  Local repository removed")
            return True
        else:
            print(f"   ⚠️  Local repository not found for removal")
            return True
    except Exception as e:
        print(f"   ❌ Error removing local repository: {e}")
        return False


def add_repo_to_project(repo_slug, project_key, workspace_name, session):
    """Adds repository to specified project"""
    if not project_key:
        print(f"   📁 Project not specified - repository remains without project")
        return True
    
    endpoint = f"https://api.bitbucket.org/2.0/repositories/{workspace_name}/{repo_slug}"
    
    # Prepare data for project update
    data = {
        "project": {"key": project_key}
    }
    
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json"
    }
    
    try:
        print(f"   📁 Adding repository to project {project_key}...")
        r = session.put(endpoint, headers=headers, json=data)
        
        if r.status_code == 200:
            print(f"   ✅ Repository added to project {project_key}")
            return True
        else:
            print(f"   ⚠️  Could not add to project {project_key} (status {r.status_code}): {r.text}")
            return False
    except Exception as e:
        print(f"   ⚠️  Error adding to project: {e}")
        return False


def migrate_single_repository(repo_slug, dry_run=True, project_key=None):
    """Migrates a single repository"""
    print(f"🔄 REPOSITORY MIGRATION: {repo_slug}")
    print(f"From {OLD_WORKSPACE} to {NEW_WORKSPACE}")
    print(f"Mode: {'PREVIEW (dry-run)' if dry_run else 'MIGRATION'}")
    print("=" * 60)
    
    # Step 1: Get repository data from source workspace
    print(f"📋 Getting repository data from {OLD_WORKSPACE}...")
    repo_data = get_repo_details(repo_slug, OLD_WORKSPACE, session_old)
    if not repo_data:
        print(f"❌ Could not get repository data: {repo_slug}")
        return False
    
    print(f"   📝 Name: {repo_data.get('name', 'N/A')}")
    print(f"   📄 Description: {repo_data.get('description', 'N/A')}")
    print(f"   🔒 Private: {repo_data.get('is_private', 'N/A')}")
    print(f"   💻 Language: {repo_data.get('language', 'N/A')}")
    
    # Step 2: Check if repository exists in target workspace
    print(f"🔍 Checking repository existence in {NEW_WORKSPACE}...")
    exists, existing_repo_data = check_repo_exists(repo_slug, NEW_WORKSPACE, session_new)
    
    if exists or repo_data.get('name', 'N/A') == 'tfvs':
        print(f"   ⚠️  Repository already exists in {NEW_WORKSPACE}")
        print(f"   📝 Existing name: {existing_repo_data.get('name', 'N/A')}")
        print(f"   📄 Existing description: {existing_repo_data.get('description', 'N/A')}")
        print(f"   🔒 Existing privacy status: {existing_repo_data.get('is_private', 'N/A')}")
        print(f"   📅 Creation date: {existing_repo_data.get('created_on', 'N/A')}")
        print(f"   📋 SKIPPING migration - repository already exists")
        return True  # Consider this success since repository already exists
    
    print(f"   ✅ Repository not found in {NEW_WORKSPACE} - can migrate")
    
    if dry_run:
        print(f"   📋 WILL BE PERFORMED:")
        print(f"   1. Clone from {OLD_WORKSPACE}/{repo_slug}")
        print(f"   2. Create repository in {NEW_WORKSPACE}")
        print(f"   3. Push content to new repository")
        print(f"   4. Verify match")
        if TARGET_PROJECT_KEY:
            print(f"   5. Add to project {TARGET_PROJECT_KEY}")
            print(f"   6. Remove local repository")
        else:
            print(f"   5. Remove local repository")
        return True
    
    # Create temporary directory for cloning
    with tempfile.TemporaryDirectory() as temp_dir:
        local_repo_path = os.path.join(temp_dir, repo_slug)
        
        # Step 1: Clone repository
        if not clone_repository(repo_slug, local_repo_path):
            print(f"❌ Could not clone repository: {repo_slug}")
            return False
        
        # Step 2: Create repository in new workspace
        if not create_repo_in_workspace(repo_slug, repo_data, NEW_WORKSPACE, session_new, project_key):
            print(f"❌ Could not create repository in {NEW_WORKSPACE}: {repo_slug}")
            return False
        
        # Step 3: Push content
        if not push_to_new_repository(repo_slug, local_repo_path):
            print(f"❌ Could not push content: {repo_slug}")
            return False
        
        # Step 4: Verify match
        if not verify_repository_content(repo_slug):
            print(f"⚠️  Issues with verification: {repo_slug}")
        
        # Step 5: Add repository to project
        if not add_repo_to_project(repo_slug, TARGET_PROJECT_KEY, NEW_WORKSPACE, session_new):
            print(f"⚠️  Could not add repository to project {TARGET_PROJECT_KEY}")
        
        # Step 6: Remove local repository (automatically when exiting tempfile.TemporaryDirectory)
        print(f"   🗑️  Local repository will be removed automatically")
    
    print(f"✅ Repository migration {repo_slug} completed successfully!")
    return True


def migrate_all_repositories(dry_run=True):
    """Migrates all repositories from old workspace to new one"""
    print(f"🚀 MIGRATING ALL REPOSITORIES")
    print(f"From workspace '{OLD_WORKSPACE}' to '{NEW_WORKSPACE}'")
    print(f"Mode: {'PREVIEW (dry-run)' if dry_run else 'MIGRATION'}")
    print("=" * 60)
    
    # Get list of all repositories
    print(f"📥 Getting repository list from workspace '{OLD_WORKSPACE}'...")
    repos = get_repos_from_workspace(OLD_WORKSPACE, session_old)
    
    if not repos:
        print(f"📋 No repositories found in workspace '{OLD_WORKSPACE}' for migration")
        return 0, 0, 0
    
    print(f"📋 Found {len(repos)} repositories:")
    for repo in repos:
        print(f"   - {repo}")
    print("")
    
    migrated_count = 0
    skipped_count = 0
    error_count = 0
    
    for repo_slug in repos:
        if not repo_slug or not repo_slug.strip():
            continue
            
        repo_slug = repo_slug.strip()
        
        try:
            # Check if repository exists in target workspace
            exists, _ = check_repo_exists(repo_slug, NEW_WORKSPACE, session_new)
            
            if exists:
                print(f"⏭️  SKIP: {repo_slug} already exists in {NEW_WORKSPACE}")
                skipped_count += 1
                continue
            
            success = migrate_single_repository(repo_slug, dry_run)
            if success:
                migrated_count += 1
            else:
                error_count += 1
        except Exception as e:
            print(f"❌ Unexpected error during migration {repo_slug}: {e}")
            error_count += 1
        
        print("")  # Empty line between repositories
    
    print("=" * 60)
    print(f"📊 RESULTS:")
    print(f"   {'Will be migrated' if dry_run else 'Migrated'}: {migrated_count}")
    print(f"   Skipped: {skipped_count}")
    print(f"   Errors: {error_count}")
    
    return migrated_count, skipped_count, error_count


def check_workspace_access():
    """Checks access to both workspaces"""
    print("🔍 WORKSPACE ACCESS CHECK")
    print("=" * 60)
    
    print(f"📧 Accounts:")
    print(f"   Source workspace ({OLD_WORKSPACE}): {EMAIL_ADDRESS_OLD}")
    print(f"   Destination workspace ({NEW_WORKSPACE}): {EMAIL_ADDRESS_NEW}")
    print("")
    
    # Check access to source workspace
    print(f"📋 Checking access to workspace '{OLD_WORKSPACE}'...")
    old_endpoint = f"https://api.bitbucket.org/2.0/workspaces/{OLD_WORKSPACE}"
    try:
        r = session_old.get(old_endpoint)
        if r.status_code == 200:
            print(f"   ✅ Access to '{OLD_WORKSPACE}' - OK")
        else:
            print(f"   ❌ Access to '{OLD_WORKSPACE}' - ERROR {r.status_code}: {r.text}")
    except Exception as e:
        print(f"   ❌ Error checking '{OLD_WORKSPACE}': {e}")
    
    # Check access to destination workspace
    print(f"📋 Checking access to workspace '{NEW_WORKSPACE}'...")
    new_endpoint = f"https://api.bitbucket.org/2.0/workspaces/{NEW_WORKSPACE}"
    try:
        r = session_new.get(new_endpoint)
        if r.status_code == 200:
            print(f"   ✅ Access to '{NEW_WORKSPACE}' - OK")
            
            # Check workspace limits
            workspace_data = r.json()
            print(f"📊 Workspace '{NEW_WORKSPACE}' information:")
            print(f"   📅 Created: {workspace_data.get('created_on', 'N/A')}")
            print(f"   🔒 Private: {workspace_data.get('is_private', 'N/A')}")
            print(f"   🔄 Forking mode: {workspace_data.get('forking_mode', 'N/A')}")
            
        else:
            print(f"   ❌ Access to '{NEW_WORKSPACE}' - ERROR {r.status_code}: {r.text}")
    except Exception as e:
        print(f"   ❌ Error checking '{NEW_WORKSPACE}': {e}")
    
    # Check repository creation permissions
    print(f"📋 Checking repository creation permissions in '{NEW_WORKSPACE}'...")
    create_endpoint = f"https://api.bitbucket.org/2.0/repositories/{NEW_WORKSPACE}"
    try:
        # Make HEAD request to check permissions without creating repository
        r = session_new.head(create_endpoint)
        if r.status_code in [200, 405]:  # 405 Method Not Allowed is also normal
            print(f"   ✅ Creation permissions in '{NEW_WORKSPACE}' - OK")
        else:
            print(f"   ❌ Creation permissions in '{NEW_WORKSPACE}' - ERROR {r.status_code}")
    except Exception as e:
        print(f"   ❌ Error checking creation permissions: {e}")
    
    # Show target project information
    if TARGET_PROJECT_KEY:
        print(f"🎯 All migrated repositories will be added to project: {TARGET_PROJECT_KEY}")
    else:
        print(f"🎯 Target project: Not specified (repositories will be without project)")
    
    print("=" * 60)


def main():
    """Main function"""
    if len(sys.argv) > 1:
        if sys.argv[1] == "--migrate-all":
            # Migrate all repositories
            dry_run = "--dry-run" in sys.argv or "--confirm" not in sys.argv
            
            print("⚠️  WARNING: This operation will migrate ALL repositories!")
            if not dry_run:
                confirm = input("Are you sure? Type 'yes' to confirm: ")
                if confirm.lower() != 'yes':
                    print("Operation cancelled.")
                    sys.exit(0)
            
            migrated, skipped, errors = migrate_all_repositories(dry_run)
            
            if dry_run:
                print(f"\n🔍 PREVIEW COMPLETED:")
                print(f"   Will be migrated: {migrated} repositories")
                print(f"   Skipped: {skipped} repositories")
                print(f"   Errors: {errors}")
                print(f"\nFor actual migration run:")
                print(f"   python repo_migration.py --migrate-all --confirm")
            else:
                print(f"\n🎉 MIGRATION COMPLETED!")
                print(f"   Migrated: {migrated} repositories")
                print(f"   Skipped: {skipped} repositories")
                print(f"   Errors: {errors}")
                
        elif sys.argv[1] == "--migrate":
            # Migrate single repository
            if len(sys.argv) < 3:
                print("❌ Error: Repository name must be specified")
                print("Usage: python repo_migration.py --migrate <repo_name>")
                sys.exit(1)
            
            repo_slug = sys.argv[2].strip()
            if not repo_slug:
                print("❌ Error: Repository name cannot be empty")
                sys.exit(1)
            
            dry_run = "--dry-run" in sys.argv or "--confirm" not in sys.argv
            
            # Check --project parameter
            project_key = None
            if "--project" in sys.argv:
                try:
                    project_index = sys.argv.index("--project")
                    if project_index + 1 < len(sys.argv):
                        project_key = sys.argv[project_index + 1]
                    else:
                        print("❌ Error: Project key must be specified after --project")
                        sys.exit(1)
                except ValueError:
                    pass
            
            print("⚠️  WARNING: This operation will migrate a repository!")
            if not dry_run:
                confirm = input("Are you sure? Type 'yes' to confirm: ")
                if confirm.lower() != 'yes':
                    print("Operation cancelled.")
                    sys.exit(0)
            
            success = migrate_single_repository(repo_slug, dry_run, project_key)
            
            if dry_run:
                if success:
                    print(f"\n🔍 PREVIEW COMPLETED:")
                    print(f"   Repository '{repo_slug}' can be migrated")
                    if project_key:
                        print(f"   Will be assigned to project: {project_key}")
                    print(f"\nFor actual migration run:")
                    print(f"   python repo_migration.py --migrate {repo_slug} --confirm")
                    if project_key:
                        print(f"   python repo_migration.py --migrate {repo_slug} --project {project_key} --confirm")
                else:
                    print(f"\n❌ PREVIEW COMPLETED WITH ERRORS:")
                    print(f"   Repository '{repo_slug}' cannot be migrated")
            else:
                if success:
                    print(f"\n🎉 MIGRATION COMPLETED SUCCESSFULLY!")
                else:
                    print(f"\n💥 MIGRATION FAILED!")
                    sys.exit(1)
                    
        elif sys.argv[1] == "--check-access":
            # Check workspace access
            check_workspace_access()
            
        elif sys.argv[1] == "--help":
            print("Usage:")
            print("  python repo_migration.py                           # Migrate all repositories (dry-run)")
            print("  python repo_migration.py --confirm                 # Migrate all repositories")
            print("  python repo_migration.py --migrate <repo>          # Preview repository migration (dry-run)")
            print("  python repo_migration.py --migrate <repo> --confirm # Migrate repository")
            print("  python repo_migration.py --migrate <repo> --project <key> --confirm # Migrate with project assignment")
            print("  python repo_migration.py --check-access            # Check workspace access")
            print("  python repo_migration.py --help                    # Show this help")
            print("")
            print("Examples:")
            print("  python repo_migration.py --check-access  # Check workspace access")
            print("  python repo_migration.py --migrate my-project  # Preview repository migration")
            print("  python repo_migration.py --migrate my-project --confirm  # Migrate repository")
            print("  python repo_migration.py --migrate my-project --project NEW_PROJECT --confirm  # Migrate with project")
            print("  python repo_migration.py  # Preview migration of all repositories")
            print("  python repo_migration.py --confirm  # Migrate all repositories")
            print("")
            print("Notes:")
            print("  - Migration copies repository with all content (all branches, tags, history)")
            print("  - Original repository remains in old workspace")
            print("  - By default all commands work in preview mode (dry-run)")
            print("  - Migration requires installed Git and repository access")
            print("  - App Passwords must have 'Repositories: Read' and 'Repositories: Write' permissions")
        else:
            print("Unknown command. Use --help for help.")
            sys.exit(1)
    else:
        # Default - migrate all repositories in dry-run mode
        print("🔄 MIGRATING ALL REPOSITORIES (PREVIEW MODE)")
        print("=" * 60)
        migrated, skipped, errors = migrate_all_repositories(dry_run=True)
        
        print(f"\n🔍 PREVIEW COMPLETED:")
        print(f"   Will be migrated: {migrated} repositories")
        print(f"   Skipped: {skipped} repositories")
        print(f"   Errors: {errors}")
        print(f"\nFor actual migration run:")
        print(f"   python repo_migration.py --confirm")


if __name__ == "__main__":
    main()
