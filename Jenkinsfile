pipeline {
    agent { label 'traffic-windows' }
    options {
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
        timeout(time: 25, unit: 'MINUTES')
        timestamps()
    }
    triggers { pollSCM('H/5 * * * *') }
    stages {
        stage('Checkout') {
            steps { checkout scm }
        }
        stage('Test') {
            steps {
                bat 'python -m venv .venv'
                bat '".venv\\Scripts\\python.exe" -m pip install -r requirements.txt'
                bat '".venv\\Scripts\\python.exe" -m unittest discover -s tests -v'
            }
        }
        stage('Build images') {
            steps { bat 'python scripts/local_kubernetes.py build' }
        }
        stage('Deploy to local Kubernetes') {
            steps { bat 'python scripts/local_kubernetes.py deploy' }
        }
        stage('Verify proxy, writer and API scaling') {
            steps { bat 'python scripts/local_kubernetes.py verify' }
        }
    }
    post {
        success {
            script {
                def revision = bat(returnStdout: true, script: '@git rev-parse HEAD').trim()
                def causes = currentBuild.getBuildCauses().collect { it._class }.join(', ')
                writeFile file: 'ci-evidence.txt', text: "Build: ${env.BUILD_NUMBER}\nRevision: ${revision}\nCauses: ${causes}\nDeployment and live scaling check: PASS\n"
                archiveArtifacts artifacts: 'ci-evidence.txt'
            }
        }
        failure { echo 'Inspect the first failed stage and the traffic-dashboard namespace events.' }
    }
}
