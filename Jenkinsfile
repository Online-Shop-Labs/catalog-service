
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(
            numToKeepStr: '20',
            artifactNumToKeepStr: '10'
        ))
    }

    environment {
        SERVICE_NAME = 'catalog-service'
        IMAGE_NAME = 'cartnova/catalog-service'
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

                            sh '''
                                echo "=============================================="
                                echo " Validating Jenkins SonarQube Credential"
                                echo "=============================================="

                                if [ -z "$SONAR_TOKEN" ]; then
                                    echo "ERROR: SONAR_TOKEN is empty."
                                    exit 1
                                fi

                                curl --silent --show-error --fail \
                                  --user "$SONAR_TOKEN:" \
                                  http://127.0.0.1:9000/api/authentication/validate

                                echo ""
                                echo "SonarQube authentication validation completed."
                            '''

                            sh """
                                echo "=============================================="
                                echo " Running SonarQube Scanner"
                                echo "=============================================="

                                "${scannerHome}/bin/sonar-scanner" \
                                  -Dsonar.projectKey=cartnova-catalog-service \
                                  -Dsonar.projectName="CartNova Catalog Service" \
                                  -Dsonar.projectVersion=1.0 \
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
                echo 'Waiting for SonarQube Quality Gate result'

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
                echo 'Scanning source code and configuration files with Trivy'

                sh '''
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
                    docker build \
                      -t ${IMAGE_NAME}:${IMAGE_TAG} \
                      -t ${IMAGE_NAME}:build-${BUILD_NUMBER} \
                      .
                '''
            }
        }

        stage('Trivy Image Scan') {
            steps {
                echo 'Scanning the built Docker image with Trivy'

                sh '''
                    trivy image \
                      --scanners vuln,secret \
                      --severity HIGH,CRITICAL \
                      --format table \
                      ${IMAGE_NAME}:${IMAGE_TAG}
                '''
            }
        }
    }

    post {
        success {
            echo '=============================================='
            echo ' CARTNOVA CATALOG SERVICE PIPELINE SUCCESS'
            echo '=============================================='
            echo 'Unit Tests: Passed'
            echo 'SonarQube Analysis: Completed'
            echo 'Quality Gate: Passed'
            echo 'Trivy Scans: Completed'
            echo 'Docker Build: Completed'
        }

        failure {
            echo '=============================================='
            echo ' CARTNOVA CATALOG SERVICE PIPELINE FAILED'
            echo '=============================================='
            echo 'Check the failed stage in the Jenkins console output.'
        }

        always {
            echo 'CartNova Catalog Service pipeline execution finished.'
        }
    }
}
