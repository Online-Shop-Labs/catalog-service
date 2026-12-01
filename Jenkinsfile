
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
                echo 'Scanning Docker image for vulnerabilities'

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

                        echo "Generating temporary ECR authentication token..."

                        aws ecr get-login-password \
                          --region "$AWS_DEFAULT_REGION" \
                          > "$ECR_PASSWORD_FILE"

                        echo "Logging in to Amazon ECR..."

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

    }

    post {
        success {
            echo '''
            ==========================================
            CARTNOVA CATALOG SERVICE PIPELINE SUCCESS
            ==========================================
            Unit Tests: Passed
            SonarQube Analysis: Completed
            Quality Gate: Passed
            Trivy Scans: Completed
            Docker Build: Completed
            AWS ECR Push: Completed
            ==========================================
            '''
            echo "ECR Image: ${ECR_IMAGE}:${IMAGE_TAG}"
        }

        failure {
            echo 'Catalog Service pipeline failed. Check the failed stage logs.'
        }

        always {
            echo 'CartNova Catalog Service pipeline execution finished.'
        }
    }
}
