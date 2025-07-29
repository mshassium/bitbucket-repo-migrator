from requests import Session

try:
    import env

    EMAIL_ADDRESS = env.EMAIL_ADDRESS
    BITBUCKET_API_TOKEN = env.BITBUCKET_API_TOKEN
    OLD_WORKSPACE = env.OLD_WORKSPACE
    NEW_WORKSPACE = env.NEW_WORKSPACE
    CSRFTOKEN = env.CSRFTOKEN
    COOKIES = env.COOKIES

    session = Session()
    session.auth = (EMAIL_ADDRESS, BITBUCKET_API_TOKEN)
    repo_url = f"https://api.bitbucket.org/2.0/repositories/{OLD_WORKSPACE}"
    transfer_url = f"https://bitbucket.org/{OLD_WORKSPACE}/"
except [ImportError, AttributeError]:
    print(
        'Could not locate one or more attributes within the "env.py" file. '
        "Please follow the readme to ensure that all attributes are present and try again."
    )
    exit()


def get_repos(page=None, limit=1_000):
    while True:
        params = {"page": page, "limit": limit}
        endpoint = f"{repo_url}"
        r = session.get(url=endpoint, params=params)
        r_json = r.json()
        for raw_repo in r_json.get("values"):
            yield raw_repo.get("slug")

        if page == None:
            page = 1

        if r_json.get("next"):
            page += 1
        else:
            return


def transfer_repo(repo_slug):
    data = {"user": NEW_WORKSPACE}
    endpoint = transfer_url + repo_slug + "/admin/transfer"
    headers = {
        "Referer": endpoint,
        "X-CSRFToken": CSRFTOKEN,
        "cookie": COOKIES,
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.7,fr-FR;q=0.3",
        "Accept-Encoding": "gzip, deflate, br",
        "X-Requested-With": "XMLHttpRequest",
        "X-Bitbucket-Frontend": "frontbucket",
        "Content-Type": "application/x-www-form-urlencoded",
        "Origin": "https://bitbucket.org",
        "Connection": "keep-alive",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin",
    }
    r = session.post(endpoint, headers=headers, data=data)
    return r.status_code, r.text


def main():
    for repo_slug in get_repos():
        status_code, response_text = transfer_repo(repo_slug)

        if status_code == 200:
            print(f"Transfer request intiated for the repo {repo_slug}")
        else:
            print(str(status_code) + ":" + str(response_text) + " - " + repo_slug)


if __name__ == "__main__":
    main()
