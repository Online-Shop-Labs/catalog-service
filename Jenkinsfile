
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(
            logRotator(
                numToKeepStr: '20',
                artifactNumToKeepStr: '10'
            )
        )
    }

    environment {
        SERVICE_NAME = 'catalog-service'

        AWS_DEFAULT_REGION = 'ap-south-2'

        ECR_REGISTRY = '687159378885.dkr.ecr.ap-south-2.amazonaws.com'
        ECR_REPOSITORY = 'cartnova/catalog-service'
        ECR_IMAGE = '687159378885.dkr.ecr.ap-south-2.amazonaws.com/cartnova/catalog-service'

        IMAGE_TAG = "${BUILD_NUMBER}"

        HELM_REPOSITORY = 'https://github.com/Online-Shop-Labs/helm-charts.git'
        HELM_CHART_PATH = 'catalog-service'

        K8S_API_SERVER = 'https://127.0.0.1:6443'
        K8S_CA_CERT = '/etc/jenkins/kubernetes/server-ca.crt'
        K8S_NAMESPACE = 'dev'
    }

    stages {

        stage('Checkout') {
            steps {
                echo 'Checking out CartNova Catalog Service source code'
                checkout scm
            }
        }

        stage('Unit Tests') {
            steps {
                echo 'Installing dependencies and running PyTest'

                sh '''
                    set -eu

                    docker run --rm \
                      -v "$WORKSPACE:/app" \
                      -w /app \
                      python:3.12-slim \
                      sh -c "pip install --no-cache-dir -r requirements.txt && python -m pytest"
                '''
            }
        }

        stage('SonarQube Analysis') {
            steps {
                echo 'Running SonarQube source code analysis'

                script {
                    def scannerHome = tool 'CartNova-SonarScanner'

                    withCredentials([
                        string(
                            credentialsId: 'cartnova-sonar-token',
                            variable: 'SONAR_TOKEN'
                        )
                    ]) {
                        withSonarQubeEnv('CartNova-SonarQube') {
                            sh """
                                "${scannerHome}/bin/sonar-scanner" \
                                  -Dsonar.projectKey=cartnova-catalog-service \
                                  -Dsonar.projectName="CartNova Catalog Service" \
                                  -Dsonar.sources=app \
                                  -Dsonar.tests=tests \
                                  -Dsonar.python.version=3.12 \
                                  -Dsonar.sourceEncoding=UTF-8
                            """
                        }
                    }
                }
            }
        }

        stage('Quality Gate') {
            steps {
                timeout(time: 5, unit: 'MINUTES') {
                    script {
                        def qualityGate = waitForQualityGate()

                        if (qualityGate.status != 'OK') {
                            error "SonarQube Quality Gate failed: ${qualityGate.status}"
                        }

                        echo 'SonarQube Quality Gate passed.'
                    }
                }
            }
        }

        stage('Trivy Filesystem Scan') {
            steps {
                echo 'Scanning source code with Trivy'

                sh '''
                    set -eu

                    trivy fs \
                      --scanners vuln,secret,misconfig \
                      --severity HIGH,CRITICAL \
                      --format table \
                      .
                '''
            }
        }

        stage('Docker Build') {
            steps {
                echo 'Building CartNova Catalog Service Docker image'

                sh '''
                    set -eu

                    docker build --pull \
                      -t "$ECR_IMAGE:$IMAGE_TAG" \
                      .
                '''
            }
        }

        stage('Trivy Image Scan') {
            steps {
                echo 'Scanning Docker image with Trivy'

                sh '''
                    set -eu

                    trivy image \
                      --scanners vuln,secret \
                      --severity HIGH,CRITICAL \
                      --format table \
                      "$ECR_IMAGE:$IMAGE_TAG"
                '''
            }
        }

        stage('AWS ECR Login and Push') {
            steps {
                echo 'Authenticating with AWS ECR and pushing Docker image'

                withCredentials([
                    usernamePassword(
                        credentialsId: 'cartnova-aws-credentials',
                        usernameVariable: 'AWS_ACCESS_KEY_ID',
                        passwordVariable: 'AWS_SECRET_ACCESS_KEY'
                    )
                ]) {
                    sh '''
                        set -eu
                        set +x
                        umask 077

                        ECR_PASSWORD_FILE="$(mktemp)"

                        cleanup() {
                            rm -f "$ECR_PASSWORD_FILE"
                            docker logout "$ECR_REGISTRY" >/dev/null 2>&1 || true
                        }

                        trap cleanup EXIT

                        echo "Checking AWS identity..."
                        aws sts get-caller-identity

                        echo "Generating ECR authentication token..."

                        aws ecr get-login-password \
                          --region "$AWS_DEFAULT_REGION" \
                          > "$ECR_PASSWORD_FILE"

                        echo "Logging in to ECR..."

                        docker login \
                          --username AWS \
                          --password-stdin "$ECR_REGISTRY" \
                          < "$ECR_PASSWORD_FILE"

                        echo "Pushing image: $ECR_IMAGE:$IMAGE_TAG"

                        docker push "$ECR_IMAGE:$IMAGE_TAG"

                        echo "Docker image successfully pushed to ECR."
                    '''
                }
            }
        }

        stage('Prepare Kubernetes Access') {
            steps {
                echo 'Preparing temporary Kubernetes deployment credentials'

                withCredentials([
                    string(
                        credentialsId: 'cartnova-k3s-deployer-token',
                        variable: 'K8S_TOKEN'
                    )
                ]) {
                    sh '''
                        set -eu
                        set +x
                        umask 077

                        KUBECONFIG_FILE="$WORKSPACE/cartnova-kubeconfig"

                        cleanup() {
                            rm -f "$KUBECONFIG_FILE"
                        }

                        trap cleanup EXIT

                        if [ ! -r "$K8S_CA_CERT" ]; then
                            echo "ERROR: Jenkins cannot read Kubernetes CA."
                            exit 1
                        fi

                        cat > "$KUBECONFIG_FILE" <<EOF
apiVersion: v1
kind: Config
clusters:
- cluster:
    certificate-authority: $K8S_CA_CERT
    server: $K8S_API_SERVER
  name: cartnova-k3s
contexts:
- context:
    cluster: cartnova-k3s
    namespace: $K8S_NAMESPACE
    user: cartnova-jenkins
  name: cartnova-dev
current-context: cartnova-dev
users:
- name: cartnova-jenkins
  user:
    token: $K8S_TOKEN
EOF

                        chmod 600 "$KUBECONFIG_FILE"
                        export KUBECONFIG="$KUBECONFIG_FILE"

                        echo "Checking Kubernetes authentication..."

                        kubectl auth can-i get deployments \
                          --namespace "$K8S_NAMESPACE"

                        kubectl get pods \
                          --namespace "$K8S_NAMESPACE"

                        echo "Kubernetes authentication successful."
                    '''
                }
            }
        }

        stage('Prepare ECR Image Pull Secret') {
            steps {
                echo 'Creating or refreshing Kubernetes ECR credentials'

                withCredentials([
                    usernamePassword(
                        credentialsId: 'cartnova-aws-credentials',
                        usernameVariable: 'AWS_ACCESS_KEY_ID',
                        passwordVariable: 'AWS_SECRET_ACCESS_KEY'
                    ),
                    string(
                        credentialsId: 'cartnova-k3s-deployer-token',
                        variable: 'K8S_TOKEN'
                    )
                ]) {
                    sh '''
                        set -eu
                        set +x
                        umask 077

                        KUBECONFIG_FILE="$WORKSPACE/cartnova-kubeconfig"
                        DOCKER_CONFIG_JSON="$(mktemp)"

                        cleanup() {
                            rm -f "$KUBECONFIG_FILE" "$DOCKER_CONFIG_JSON"
                            unset ECR_PASSWORD || true
                        }

                        trap cleanup EXIT

                        cat > "$KUBECONFIG_FILE" <<EOF
apiVersion: v1
kind: Config
clusters:
- cluster:
    certificate-authority: $K8S_CA_CERT
    server: $K8S_API_SERVER
  name: cartnova-k3s
contexts:
- context:
    cluster: cartnova-k3s
    namespace: $K8S_NAMESPACE
    user: cartnova-jenkins
  name: cartnova-dev
current-context: cartnova-dev
users:
- name: cartnova-jenkins
  user:
    token: $K8S_TOKEN
EOF

                        chmod 600 "$KUBECONFIG_FILE"
                        export KUBECONFIG="$KUBECONFIG_FILE"

                        echo "Getting temporary ECR authentication..."

                        ECR_PASSWORD="$(aws ecr get-login-password \
                          --region "$AWS_DEFAULT_REGION")"

                        export ECR_PASSWORD

                        echo "Generating Kubernetes Docker registry configuration..."

                        python3 - <<'PY' > "$DOCKER_CONFIG_JSON"
import base64
import json
import os

registry = os.environ["ECR_REGISTRY"]
password = os.environ["ECR_PASSWORD"]

auth = base64.b64encode(
    f"AWS:{password}".encode()
).decode()

config = {
    "auths": {
        registry: {
            "username": "AWS",
            "password": password,
            "auth": auth
        }
    }
}

print(json.dumps(config))
PY

                        chmod 600 "$DOCKER_CONFIG_JSON"

                        echo "Applying ECR image pull secret..."

                        kubectl create secret generic cartnova-ecr-secret \
                          --namespace "$K8S_NAMESPACE" \
                          --from-file=.dockerconfigjson="$DOCKER_CONFIG_JSON" \
                          --type=kubernetes.io/dockerconfigjson \
                          --dry-run=client \
                          -o yaml | kubectl apply -f -

                        echo "ECR image pull secret configured."
                    '''
                }
            }
        }

        stage('Deploy to Kubernetes Dev') {
            steps {
                echo 'Deploying Catalog Service to Kubernetes Dev'

                withCredentials([
                    string(
                        credentialsId: 'cartnova-k3s-deployer-token',
                        variable: 'K8S_TOKEN'
                    )
                ]) {
                    sh '''
                        set -eu
                        set +x
                        umask 077

                        KUBECONFIG_FILE="$WORKSPACE/cartnova-kubeconfig"
                        HELM_DIR="$(mktemp -d "$WORKSPACE/cartnova-helm.XXXXXX")"

                        cleanup() {
                            rm -f "$KUBECONFIG_FILE"
                            rm -rf "$HELM_DIR"
                        }

                        trap cleanup EXIT

                        cat > "$KUBECONFIG_FILE" <<EOF
apiVersion: v1
kind: Config
clusters:
- cluster:
    certificate-authority: $K8S_CA_CERT
    server: $K8S_API_SERVER
  name: cartnova-k3s
contexts:
- context:
    cluster: cartnova-k3s
    namespace: $K8S_NAMESPACE
    user: cartnova-jenkins
  name: cartnova-dev
current-context: cartnova-dev
users:
- name: cartnova-jenkins
  user:
    token: $K8S_TOKEN
EOF

                        chmod 600 "$KUBECONFIG_FILE"
                        export KUBECONFIG="$KUBECONFIG_FILE"

                        echo "Downloading Helm chart repository..."

                        git clone --depth 1 \
                          "$HELM_REPOSITORY" \
                          "$HELM_DIR"

                        CHART="$HELM_DIR/$HELM_CHART_PATH"

                        if [ ! -f "$CHART/Chart.yaml" ]; then
                            echo "ERROR: Helm chart not found."
                            exit 1
                        fi

                        echo "Validating Helm chart..."

                        helm lint "$CHART"

                        echo "Deploying image tag: $IMAGE_TAG"

                        helm upgrade --install catalog-service "$CHART" \
                          --namespace "$K8S_NAMESPACE" \
                          --set-string image.repository="$ECR_IMAGE" \
                          --set-string image.tag="$IMAGE_TAG" \
                          --wait \
                          --timeout 180s

                        echo "Helm deployment completed."
                    '''
                }
            }
        }

        stage('Verify Kubernetes Deployment') {
            steps {
                echo 'Verifying Catalog Service rollout'

                withCredentials([
                    string(
                        credentialsId: 'cartnova-k3s-deployer-token',
                        variable: 'K8S_TOKEN'
                    )
                ]) {
                    sh '''
                        set -eu
                        set +x
                        umask 077

                        KUBECONFIG_FILE="$WORKSPACE/cartnova-kubeconfig"

                        cleanup() {
                            rm -f "$KUBECONFIG_FILE"
                        }

                        trap cleanup EXIT

                        cat > "$KUBECONFIG_FILE" <<EOF
apiVersion: v1
kind: Config
clusters:
- cluster:
    certificate-authority: $K8S_CA_CERT
    server: $K8S_API_SERVER
  name: cartnova-k3s
contexts:
- context:
    cluster: cartnova-k3s
    namespace: $K8S_NAMESPACE
    user: cartnova-jenkins
  name: cartnova-dev
current-context: cartnova-dev
users:
- name: cartnova-jenkins
  user:
    token: $K8S_TOKEN
EOF

                        chmod 600 "$KUBECONFIG_FILE"
                        export KUBECONFIG="$KUBECONFIG_FILE"

                        echo "Checking deployment rollout..."

                        kubectl rollout status \
                          deployment/catalog-service \
                          --namespace "$K8S_NAMESPACE" \
                          --timeout=180s

                        echo
                        echo "Deployment:"
                        kubectl get deployment \
                          catalog-service \
                          --namespace "$K8S_NAMESPACE"

                        echo
                        echo "Pods:"
                        kubectl get pods \
                          --namespace "$K8S_NAMESPACE" \
                          -o wide

                        echo
                        echo "Services:"
                        kubectl get services \
                          --namespace "$K8S_NAMESPACE"

                        echo
                        echo "Deployed image:"
                        kubectl get deployment catalog-service \
                          --namespace "$K8S_NAMESPACE" \
                          -o jsonpath='{.spec.template.spec.containers[0].image}'

                        echo
                        echo "Kubernetes deployment verification completed."
                    '''
                }
            }
        }
    }

    post {
        success {
            echo '''
            ==================================================
            CARTNOVA CATALOG SERVICE CI/CD PIPELINE SUCCESS
            ==================================================
            Checkout: Completed
            Unit Tests: Passed
            SonarQube Analysis: Completed
            Quality Gate: Passed
            Trivy Filesystem Scan: Completed
            Docker Build: Completed
            Trivy Image Scan: Completed
            ECR Push: Completed
            Kubernetes Authentication: Completed
            ECR Image Pull Secret: Configured
            Helm Deployment: Completed
            Kubernetes Rollout: Verified
            ==================================================
            '''

            echo "ECR Image: ${ECR_IMAGE}:${IMAGE_TAG}"
            echo "Kubernetes Namespace: ${K8S_NAMESPACE}"
        }

        failure {
            echo '''
            ==================================================
            CARTNOVA CATALOG SERVICE CI/CD PIPELINE FAILED
            ==================================================
            Check the failed stage and its console output.
            ==================================================
            '''
        }

        always {
            echo 'CartNova Catalog Service CI/CD execution finished.'
        }
    }
}
