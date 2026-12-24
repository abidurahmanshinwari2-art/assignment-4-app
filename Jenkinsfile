pipeline {
    agent any
    options {
        disableConcurrentBuilds()
        skipDefaultCheckout(true)
        timeout(time: 8, unit: 'MINUTES')
    }
    triggers { githubPush() }
    environment {
        IMAGE = 'abidkhan2/assignment-4-app'
        KUBECONFIG = '/var/lib/jenkins/.kube/a4'
    }
    stages {
        stage('Checkout main') {
            steps {
                git branch: 'main', url: 'https://github.com/abidurahmanshinwari2-art/assignment-4-app.git'
                script {
                    env.TAG = sh(script: 'git rev-parse HEAD', returnStdout: true).trim()
                }
                sh '''python3 -c 'from pathlib import Path
delay = float(Path("RESPONSE_DELAY").read_text().strip())
assert 0 <= delay <= 5
print("Home page delay in seconds", delay)' '''
            }
        }
        stage('Build') {
            steps {
                sh 'docker build -t "$IMAGE:$TAG" .'
            }
        }
        stage('Publish') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-a4',
                        usernameVariable: 'DH_USER', passwordVariable: 'DH_TOKEN')]) {
                    sh '''
                        set +x
                        set -eu
                        export DOCKER_CONFIG=$(mktemp -d)
                        trap 'rm -f "$DOCKER_CONFIG/config.json"; rmdir "$DOCKER_CONFIG"' EXIT
                        printf '%s' "$DH_TOKEN" | docker login -u "$DH_USER" --password-stdin
                        docker push "$IMAGE:$TAG"
                    '''
                }
            }
        }
        stage('Roll out and verify') {
            steps {
                sh '''
                    set -eu
                    /usr/local/bin/kubectl set image deployment/web web="docker.io/$IMAGE:$TAG"
                    /usr/local/bin/kubectl rollout status deployment/web --timeout=180s
                    curl -fsS --max-time 12 -o /dev/null -w 'Home page took %{time_total}s' \
                      "http://$(hostname -I | cut -d' ' -f1):30080/"
                '''
            }
        }
    }
}
