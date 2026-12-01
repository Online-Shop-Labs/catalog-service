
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
    }

    post {
        success {
            echo 'Catalog Service pipeline completed successfully.'
            echo 'Tests, SonarQube analysis, Quality Gate, Trivy scan and Docker build completed.'
        }

        failure {
            echo 'Catalog Service pipeline failed. Check the stage logs.'
        }

        always {
            echo 'CartNova Catalog Service pipeline execution finished.'
        }
    }
}
