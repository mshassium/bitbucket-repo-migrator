# Email addresses for both workspaces
EMAIL_ADDRESS_OLD = "your-email@old-workspace.com"  # Email for source workspace
EMAIL_ADDRESS_NEW = "your-email@new-workspace.com"  # Email for destination workspace

# API Tokens for repository management operations
# Create these in Bitbucket Settings > API tokens with "Repositories: Read" and "Repositories: Write" permissions
BITBUCKET_API_TOKEN_OLD = "your-api-token-for-old-workspace"  # API Token for source workspace
BITBUCKET_API_TOKEN_NEW = "your-api-token-for-new-workspace"  # API Token for destination workspace

# App Passwords for Git operations (REQUIRED for copying repository content)
# Create these in Bitbucket Settings > App passwords with "Repositories: Read" and "Repositories: Write" permissions
# Note: Since September 2025, App Passwords are replaced by API tokens for Git operations
# You can use the same API tokens as above for Git operations
BITBUCKET_APP_PASSWORD_OLD = "your-app-password-for-old-workspace"  # App Password for source workspace
BITBUCKET_APP_PASSWORD_NEW = "your-app-password-for-new-workspace"  # App Password for destination workspace

# Workspace configuration
OLD_WORKSPACE = "source-workspace"  # Source workspace slug/id
NEW_WORKSPACE = "destination-workspace"  # Destination workspace slug/id
TARGET_PROJECT_KEY = ""  # Optional: Project key in destination workspace (leave empty for no project)

# SSH Configuration (optional)
# If you want to use SSH instead of HTTPS for Git operations, configure these paths
SSH_KEY_PATH_OLD = ""  # Path to SSH private key for source workspace (e.g., ~/.ssh/id_rsa)
SSH_KEY_PATH_NEW = ""  # Path to SSH private key for destination workspace (e.g., ~/.ssh/id_rsa)

# Legacy fields (not used in new version but kept for compatibility)
CSRFTOKEN = ""  # Not used in new version
COOKIES = ""  # Not used in new version
