// =====================================================================
// CI/CD Pipeline - CSC336 Assignment 3
// Stages: Lint -> Build -> Containerized Deployment -> Selenium Tests
// Post:   Email notification (success AND failure) with report.xml
// Triggered automatically by a GitHub webhook on every push.
// =====================================================================
pipeline {
    agent any

    // Trigger the pipeline when GitHub sends a push webhook
    triggers {
        githubPush()
    }

    environment {
        NET        = 'pdc-net'                               // Docker network shared by all containers
        APP_IMG    = "notes-app:${BUILD_NUMBER}"             // app image, tagged with build number
        TEST_IMG   = "notes-selenium:${BUILD_NUMBER}"        // selenium test image
        DB_PASS    = 'rootpass'                              // demo only - use Jenkins Credentials in production
        EMAIL_TO   = 'mazharafzal035@gmail.com'                   // <-- PUT YOUR EMAIL HERE
    }

    stages {

        // ---------------- Stage 1: Code Linting ----------------
        stage('Code Linting') {
            steps {
                // Fetch the code from GitHub
                checkout scm
                script {
                    // Run flake8 inside a clean Python container (Docker Pipeline plugin)
                    docker.image('python:3.11-slim').inside {
                        sh '''
                            python -m venv /tmp/venv
                            . /tmp/venv/bin/activate
                            pip install -q flake8

                            echo "=== Checking for syntax errors / undefined names (build fails on these) ==="
                            flake8 app/ --count --select=E9,F63,F7,F82 --show-source --statistics

                            echo "=== Full style report (does not fail the build) ==="
                            flake8 app/ --count --exit-zero --max-line-length=100 --statistics \
                                   --output-file=flake8-report.txt
                            cat flake8-report.txt || true
                        '''
                    }
                }
            }
            post {
                always {
                    // Keep the lint report as a build artifact
                    archiveArtifacts artifacts: 'flake8-report.txt', allowEmptyArchive: true
                }
            }
        }

        // ---------------- Stage 2: Code Build ----------------
        stage('Code Build') {
            steps {
                script {
                    // Resolve dependencies and compile all Python files
                    docker.image('python:3.11-slim').inside {
                        sh '''
                            python -m venv /tmp/venv
                            . /tmp/venv/bin/activate
                            pip install -q -r app/requirements.txt
                            python -m compileall -q app/
                            echo "Build successful: dependencies installed and code compiled."
                        '''
                    }
                    // Build the Docker image of the web application
                    docker.build(env.APP_IMG, 'app')
                }
            }
        }

        // ---------------- Stage 3: Containerized Deployment ----------------
        stage('Containerized Deployment') {
            steps {
                sh '''
                    # Create network (ignore error if it already exists)
                    docker network create $NET || true

                    # Remove old containers from previous builds
                    docker rm -f webapp mysql-db || true

                    # 1) Database Server in its own container
                    docker run -d --name mysql-db --network $NET \
                        -e MYSQL_ROOT_PASSWORD=$DB_PASS \
                        -e MYSQL_DATABASE=notesdb \
                        mysql:8.0

                    # 2) Web application in a separate container, published on port 5000
                    docker run -d --name webapp --network $NET -p 5000:5000 \
                        -e DB_HOST=mysql-db \
                        -e DB_USER=root \
                        -e DB_PASSWORD=$DB_PASS \
                        -e DB_NAME=notesdb \
                        $APP_IMG

                    # 3) Wait until the app is up AND can reach the database
                    echo "Waiting for application to become healthy..."
                    for i in $(seq 1 40); do
                        if curl -fs http://localhost:5000/health; then
                            echo ""
                            echo "Application is reachable on port 5000 and connected to MySQL."
                            break
                        fi
                        sleep 3
                    done

                    # Final check - fails the stage if the app is not accessible
                    curl -f http://localhost:5000/health
                    docker ps
                '''
            }
        }

        // ---------------- Stage 4: Containerized Selenium Testing ----------------
        stage('Selenium Testing') {
            steps {
                sh '''
                    # Designated folder for test reports
                    mkdir -p reports
                    rm -f reports/report.xml

                    # Build a separate image containing the Selenium tests + dependencies
                    docker build -t $TEST_IMG tests/

                    # Run tests in a container on the same network as the app.
                    # The reports folder is mounted so report.xml lands in the Jenkins workspace.
                    docker run --rm --network $NET \
                        -e APP_URL=http://webapp:5000 \
                        -e HOME=/tmp \
                        --user $(id -u):$(id -g) \
                        -v "$WORKSPACE/reports:/tests/reports" \
                        $TEST_IMG
                '''
            }
            post {
                always {
                    // Publish results in Jenkins (Test Result page) and archive the XML
                    junit allowEmptyResults: true, testResults: 'reports/report.xml'
                    archiveArtifacts artifacts: 'reports/*.xml', allowEmptyArchive: true
                }
            }
        }
    }

    // ---------------- Stage 5: Email Notification ----------------
    post {
        always {
            // 'always' = sent for both SUCCESS and FAILURE
            emailext(
                to: "${EMAIL_TO}",
                subject: "Jenkins Build #${BUILD_NUMBER} - ${currentBuild.currentResult} - ${JOB_NAME}",
                mimeType: 'text/html',
                body: """
                    <h2>CI/CD Pipeline Finished</h2>
                    <p><b>Job:</b> ${JOB_NAME}</p>
                    <p><b>Build Number:</b> ${BUILD_NUMBER}</p>
                    <p><b>Status:</b> ${currentBuild.currentResult}</p>
                    <p><b>Build URL:</b> <a href="${BUILD_URL}">${BUILD_URL}</a></p>
                    <p>The Selenium test report (report.xml, JUnit XML format) is attached.</p>
                """,
                attachmentsPattern: 'reports/report.xml'
            )
        }
    }
}
