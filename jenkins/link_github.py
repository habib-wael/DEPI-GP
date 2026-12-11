"""Connect the existing local Jenkins job to its private GitHub repository."""
import base64
import getpass
import http.cookiejar
import json
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET


JENKINS = "http://127.0.0.1:8090"
JOB = "/job/traffic-dashboard"
REPO = "ziadwaleed1/intelligent-traffic-dashboard"
GIT_URL = f"https://github.com/{REPO}.git"
LOCAL_URL = "git://127.0.0.1:9418/traffic.git"
CREDENTIAL = "traffic-dashboard-github-read"
DOMAIN = "/credentials/store/system/domain/_"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def update_source(xml):
    root = ET.fromstring(xml)
    definition = root.find("definition")
    if definition is None or definition.findtext("scriptPath") != "Jenkinsfile":
        raise ValueError("The existing job does not use the expected Jenkinsfile.")
    remotes = definition.findall("./scm/userRemoteConfigs/*")
    if len(remotes) != 1 or remotes[0].findtext("url") not in (LOCAL_URL, GIT_URL):
        raise ValueError("Unexpected job source. Review the job configuration.")
    if definition.findtext("./scm/branches/*/name") != "*/main":
        raise ValueError("The job is not configured to build */main.")
    remote = remotes[0]
    remote.find("url").text = GIT_URL
    credential = remote.find("credentialsId")
    if credential is None:
        credential = ET.SubElement(remote, "credentialsId")
    credential.text = CREDENTIAL
    return ET.tostring(root, encoding="utf-8")


def main():
    local = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect(),
                                        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    print("Step 1: Sign in to local Jenkins. Your GitHub token is used later.")
    print("Check your Jenkins login name in your signed-in browser: " + JENKINS + "/whoAmI/api/json")
    username = input("Jenkins username (the name field): ").strip()
    password = getpass.getpass("Jenkins account password or Jenkins API token (hidden): ")
    auth = base64.b64encode(f"{username}:{password}".encode()).decode()
    del password
    headers = {"Authorization": "Basic " + auth}

    def request(path, body=None):
        req = urllib.request.Request(JENKINS + path, data=body, headers=headers)
        if body is not None:
            req.add_header("Content-Type", "application/xml; charset=utf-8")
        with local.open(req, timeout=30) as response:
            return response.read()

    original = request(JOB + "/config.xml")
    updated = update_source(original)
    crumb = json.loads(request("/crumbIssuer/api/json"))
    headers[crumb["crumbRequestField"]] = crumb["crumb"]
    store = json.loads(request(DOMAIN + "/api/json?tree=credentials[id]"))
    exists = any(c.get("id") == CREDENTIAL for c in store["credentials"])
    if not exists:
        token = getpass.getpass("GitHub read-only token (hidden): ").strip()
        req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/contents/Jenkinsfile?ref=main",
                                     headers={"Authorization": "Bearer " + token,
                                              "User-Agent": "traffic-dashboard-setup"})
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=30) as response:
            if json.load(response).get("path") != "Jenkinsfile":
                raise ValueError("GitHub could not verify read access to Jenkinsfile.")
        item = ET.Element("com.cloudbees.plugins.credentials.impl.UsernamePasswordCredentialsImpl")
        for key, value in (("scope", "GLOBAL"), ("id", CREDENTIAL),
                           ("description", "Read intelligent-traffic-dashboard from GitHub"),
                           ("username", REPO.split("/")[0]), ("password", token)):
            ET.SubElement(item, key).text = value
        request(DOMAIN + "/createCredentials", ET.tostring(item, encoding="utf-8"))
    else:
        print("Reusing the Jenkins credential " + CREDENTIAL)
    if request(JOB + "/config.xml") != original:
        raise ValueError("Job settings changed concurrently. Rerun to use the current settings.")
    if ET.tostring(ET.fromstring(original)) != ET.tostring(ET.fromstring(updated)):
        request(JOB + "/config.xml", updated)
    saved = ET.fromstring(request(JOB + "/config.xml"))
    remote = saved.find("./definition/scm/userRemoteConfigs/*")
    if remote is None or (remote.findtext("url"), remote.findtext("credentialsId")) != (GIT_URL, CREDENTIAL):
        raise ValueError("Could not verify the saved GitHub SCM settings.")
    print("GitHub source saved and verified. Keep traffic-windows online for Jenkins polling.")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as error:
        if error.code == 401 and error.url == JENKINS + JOB + "/config.xml":
            sys.exit("Jenkins rejected the login. Verify the username and retry with your Jenkins password or a Jenkins API token.")
        sys.exit(f"HTTP {error.code} for {error.url.split('?')[0]}. Check the account and its permissions.")
    except (ValueError, OSError, ET.ParseError, KeyError) as error:
        sys.exit(f"Setup stopped: {error}")
