# ⚙️ Jenkins CI/CD: Declarative Pipelines, Credentials & Docker Automation

This guide covers modern CI/CD automation using **Jenkins**: Declarative Jenkinsfiles, secure credentials management (`withCredentials`), UI plugin setup, build triggers (Webhooks vs. SCM polling vs. Cron), and artifact archiving vs. build caching.

---

## 🗺️ What This Guide Covers

```
    Jenkins CI/CD Architecture
    ─────────────────────────────────────────────────────────────────────────────────
     1. Declarative Pipeline    →  pipeline {}, agent, environment, stages, steps, post
     2. Secrets & Credentials   →  UI Credentials Store vs. withCredentials() binding
     3. Build Triggers          →  Webhooks (Push), SCM Polling, Cron, Upstream
     4. Artifacts vs. Caching   →  archiveArtifacts, stash/unstash, persistent caching
     5. Complete Docker CI/CD   →  End-to-End Pipeline building, testing, & deploying
    ─────────────────────────────────────────────────────────────────────────────────
```

---

## 1. Declarative Pipeline Structure

A `Jenkinsfile` defines your CI/CD pipeline as code stored directly in your Git repository.

```groovy
pipeline {
    agent any  // Run on any available Jenkins worker agent

    environment {
        APP_NAME     = "mydjangofiles"
        REGISTRY_TAG = "myregistry.azurecr.io/myapp:${env.BUILD_NUMBER}"
        DEPLOY_ENV   = "production"
    }

    options {
        timeout(time: 30, unit: 'MINUTES')  # Abort if build exceeds 30 mins
        retry(2)                            # Retry failed stages up to 2 times
        ansiColor('xterm')                  # Colored console log output
    }

    stages {
        stage('Checkout') {
            steps {
                echo "Fetching latest source code..."
                checkout scm
            }
        }

        stage('Lint & Test') {
            steps {
                echo "Running unit tests inside Docker..."
                sh 'docker run --rm myapp:test pytest'
            }
        }

        stage('Build & Push Image') {
            steps {
                echo "Building Docker image ${env.REGISTRY_TAG}..."
                sh "docker build -t ${env.REGISTRY_TAG} ."
            }
        }
    }

    post {
        success {
            echo "Build #${env.BUILD_NUMBER} Succeeded! 🎉"
        }
        failure {
            echo "Build #${env.BUILD_NUMBER} Failed! 💥"
        }
        always {
            echo "Cleaning up workspace..."
            cleanWs()
        }
    }
}
```

---

## 2. Secrets & Credentials Management

### Secrets vs. Environment Variables

```
                          JENKINS VARIABLE VISIBILITY
                          ───────────────────────────

   environment { APP_ENV = "staging" }        withCredentials([string(...)]) { ... }
   ───────────────────────────────────        ──────────────────────────────────────
   • Public non-secret variables              • Highly secret (API Keys, Passwords, PAT)
   • Visible in Jenkins Console Logs          • Automatically masked (****) in build logs
   • Global lifetime during pipeline          • Temporary lifetime scoped inside block
```

---

### Using `withCredentials` in Pipelines

1. Store secret in **Manage Jenkins → Credentials → Global → Add Credentials** (e.g., ID: `DJANGO_SECRET_KEY`, Type: *Secret text*).
2. Bind the credential safely inside your `Jenkinsfile`:

```groovy
stage('Deploy Container') {
    steps {
        // Retrieve secret securely from Jenkins UI store
        withCredentials([
            string(credentialsId: 'DJANGO_SECRET_KEY', variable: 'SECRET_KEY'),
            usernamePassword(credentialsId: 'DOCKER_HUB_CREDS', usernameVariable: 'DOCKER_USER', passwordVariable: 'DOCKER_PASS')
        ]) {
            // Secrets are injected ONLY within this block
            sh '''
                echo "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin
                docker run -d -e DJANGO_SECRET_KEY="$SECRET_KEY" -p 8000:8000 myapp:latest
            '''
        }
        // $SECRET_KEY is automatically destroyed outside the withCredentials block!
    }
}
```

> [!CAUTION]
> Never print secret variables using `echo $SECRET_KEY`. Even though Jenkins attempts log masking (`****`), echoing credentials risks exposing sensitive data in raw build artifacts.

---

## 3. Build Triggers: Webhooks vs. Polling vs. Cron

```
                               BUILD TRIGGER TYPES
                               ───────────────────

   GitHub Webhook (Recommended)              SCM Polling (Legacy)
   ───────────────────────────              ────────────────────
   GitHub ──► HTTP POST (Push) ──► Jenkins  Jenkins ──► Polls Git every 5m ──► Git
   (Instant execution, 0 idle load)          (Delayed execution, high CPU/network load)
```

### Declarative Trigger Syntax

```groovy
pipeline {
    agent any

    triggers {
        // 1. Webhook Trigger: Starts immediately when GitHub sends a push event
        githubPush()

        // 2. Cron Trigger: Runs nightly builds at 2:00 AM
        cron('0 2 * * *')

        // 3. Poll SCM: Polls Git repository every 15 minutes (Fall-back)
        pollSCM('H/15 * * * *')
    }

    stages {
        stage('Build') {
            steps {
                echo "Triggered automatically!"
            }
        }
    }
}
```

---

## 4. Artifact Archiving vs. Build Caching

| Metric | Artifact Archiving (`archiveArtifacts`) | Stash / Unstash (`stash`) | Dependency Caching |
| :--- | :--- | :--- | :--- |
| **Purpose** | Saves immutable output files for long-term storage | Transfers temporary files between stages/nodes | Speeds up build times by reusing dependencies |
| **Lifetime** | Permanent (persists on Jenkins master) | Temporary (deleted when pipeline finishes) | Persistent across separate build runs |
| **Example** | Compiled `.jar`, PDF reports, coverage HTML | Compiled binaries passed to test stage | `~/.cache/pip`, `node_modules/` |

```groovy
stage('Build & Archive') {
    steps {
        sh './build_app.sh'
        
        # Save build outputs permanently in Jenkins UI
        archiveArtifacts artifacts: 'dist/*.whl', fingerprint: true
        
        # Temporary stash for downstream test stage
        stash name: 'compiled-code', includes: 'dist/*'
    }
}
```

---

## 5. Complete End-to-End Docker + Django CI/CD Pipeline

```groovy
pipeline {
    agent any

    environment {
        IMAGE_NAME = "chirag33/django-app"
        APP_TAG    = "${env.IMAGE_NAME}:${env.BUILD_NUMBER}"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Build Docker Image') {
            steps {
                echo "Building image: ${env.APP_TAG}"
                sh "docker build -t ${env.APP_TAG} ."
            }
        }

        stage('Run Container Tests') {
            steps {
                echo "Running unit tests in container..."
                sh "docker run --rm ${env.APP_TAG} python manage.py test"
            }
        }

        stage('Push to Docker Hub') {
            when {
                branch 'main'
            }
            steps {
                withCredentials([usernamePassword(credentialsId: 'docker-hub-credentials', usernameVariable: 'USER', passwordVariable: 'PASS')]) {
                    sh '''
                        echo "$PASS" | docker login -u "$USER" --password-stdin
                        docker push ${env.APP_TAG}
                        docker tag ${env.APP_TAG} ${env.IMAGE_NAME}:latest
                        docker push ${env.IMAGE_NAME}:latest
                    '''
                }
            }
        }

        stage('Deploy Application') {
            when {
                branch 'main'
            }
            steps {
                echo "Deploying update via Docker Compose..."
                sh "docker-compose up -d --build"
            }
        }
    }

    post {
        always {
            sh "docker image prune -f"
            cleanWs()
        }
    }
}
```
