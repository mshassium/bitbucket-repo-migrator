from requests import Session

try:
    import env
    username = env.username
    password = env.password
    old_workspace = env.old_workspace
    new_workspace = env.new_workspace
    csrftoken = env.csrftoken
    cookies = env.cookies

    session = Session()
    session.auth = (username, password)
    repo_url = f"https://api.bitbucket.org/2.0/repositories/{old_workspace}"
    transfer_url = f"https://bitbucket.org/{old_workspace}/"
except [ImportError, AttributeError]:
    print('Could not locate one or more attributes within the "env.py" file. '
          'Please follow the readme to ensure that all attributes are present and try again.')
    exit()  

def get_repos():
    r = session.get(repo_url)
    r_json = r.json()
    repo_list = r_json.get('values')
    for repo in repo_list:
        repo_name = repo.get('slug')
        yield repo_name.strip()

def transferRepo(repo_name):
    data = {'user': new_workspace}
    headers = {
        'content-type': 'application/x-www-form-urlencoded',
        'x-csrftoken': csrftoken,
        'accept': '*/*',
        'referer': 'https://bitbucket.org/{old_workspace}/{repo_name}/admin',
        'cookie': cookies
    }
    r = session.post(transfer_url + repo_name + '/admin/transfer', headers=headers, data=data)
    return [r.status_code, r.text]

def main():
    for result in get_repos():
        status = transferRepo(result)
        
        if status[0] == 200:
            print(f"Transfer request intiated for the repo {result}")
        else:
            print(str(status[0]) + ':' + str(status[1]) + ' - ' + result)
            
            
if __name__ == '__main__':
    main()
