# Local Jenkins CI/CD

## Start the controller

Open START_JENKINS.bat in the Git working copy on the Windows host. The first build downloads the official Jenkins LTS JDK 21 image and the Pipeline, Git and Timestamper plugins. Leave the window open until it prints the verified main revision and opens http://127.0.0.1:8090/. Jenkins configuration and build history live in the traffic-ci named volume. Reuse the launcher after a restart.

In the Unlock Jenkins screen, paste the initial administrator password. The launcher offers to copy it locally when you type y in its terminal. If the terminal closed, rerun the launcher to use that option again. Complete the setup wizard and create the local administrator account. Keep credentials on the host.

An initialization script creates one job named traffic-dashboard and one inbound agent named traffic-windows on a new controller. Existing job and node definitions are preserved. The controller has zero build executors. The Git sidecar serves the checked-out repository's .git directory read-only via git://127.0.0.1:9418/traffic.git. Sharing the controller network namespace makes the same URL accessible inside Jenkins and on the Windows host. Both published ports bind to loopback. The source repository must remain at its mounted path. For a team GitHub repository, update the job SCM URL and select a Jenkins-managed credential if needed.

## Connect the Windows build agent

1. Double-click CONNECT_JENKINS_AGENT.bat under the Windows account used for the Docker and Kubernetes tests. If prompted, enter y to install Java 21 with winget. The launcher downloads the agent JAR into D:\traffic-jenkins-agent.
2. Open Manage Jenkins > Nodes > traffic-windows. Copy the launch command, switch to the launcher and press Enter. The launcher reads the secret from the clipboard without running the copied command. Alternatively, paste just the secret at the hidden prompt. Keep the window open during builds.
3. Confirm the node is online. Its label matches the Jenkinsfile. No Docker socket or Kubernetes credentials are mounted into the controller container.

## Demonstrate the pipeline

### Connect the private GitHub source

For this project, create a fine-grained GitHub token limited to the private `ziadwaleed1/intelligent-traffic-dashboard` repository with Contents read permission and an expiration date. Double-click `LINK_JENKINS_GITHUB.bat` in the project folder. Enter the local Jenkins username and its password or API token. On the first run, paste the GitHub token at the separate hidden prompt. The launcher checks that the token can read the GitHub Jenkinsfile, creates the dedicated `traffic-dashboard-github-read` credential in Jenkins and updates the existing job's Git source. Existing builds, the Windows agent, the branch selection and the Jenkinsfile path are preserved. On repeat runs the launcher reuses the credential. Update its password through Jenkins Credentials when it expires.

The launcher confirms that the SCM configuration was saved. To confirm a real checkout, open the next build's console and check the GitHub repository URL and revision. To confirm polling, verify that a subsequent GitHub commit produces a new build with `SCMTriggerCause` and a matching archived revision. Keep the Windows agent online.

Open traffic-dashboard and select Build Now once to load the pipeline and register polling. Wait for all five stages and a successful result. Jenkins archives ci-evidence.txt with the build number, Git revision, build causes and verification result.

After that baseline succeeds, commit the next approved project change on main. Leave Jenkins and its agent running. Polling runs approximately every five minutes. Wait for a new build without pressing Build Now. Confirm the archived revision matches `git rev-parse main` and that the cause includes SCMTriggerCause. The final stage must pass the live Kubernetes scaling check. Retain evidence from both builds. The Windows workspace copy of the latest proof is normally D:\traffic-jenkins-agent\workspace\traffic-dashboard\ci-evidence.txt.

If a build stays queued, check that the Windows agent is online. If checkout fails, run `git ls-remote git://127.0.0.1:9418/traffic.git refs/heads/main` on Windows and compare with `git rev-parse main` in the original repository. If deployment fails, inspect the first failed console stage and the traffic-dashboard namespace events. To stop only CI, run `docker --context desktop-linux compose -f jenkins/compose.yml stop` from the project root. The application stack and Jenkins volume persist.

The GitHub linking helper targets the private development repository. To run a separate job from the graduation repository, use Pipeline script from SCM with https://github.com/habib-wael/DEPI-GP.git, branch */main and script path Jenkinsfile. Anonymous HTTPS checkout is sufficient while the graduation repository is public. Keep the job restricted to trusted revisions.
