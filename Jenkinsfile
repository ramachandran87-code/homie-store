pipeline {
    agent any

    triggers {
        pollSCM('H/2 * * * *')
    }

    stages {
        stage('Deploy HOMIE STORE') {
            steps {
                echo 'Connecting to HOMIE STORE EC2...'

                sh '''
                    ssh -i /var/lib/jenkins/.ssh/homie_store_deploy \
                    -o BatchMode=yes \
                    ubuntu@172.31.6.0 \
                    'cd /home/ubuntu/homie-store && git pull origin master && docker compose up -d --build'
                '''
            }
        }

        stage('Verify Deployment') {
            steps {
                sh '''
                    ssh -i /var/lib/jenkins/.ssh/homie_store_deploy \
                    ubuntu@172.31.6.0 \
                    'curl -fsS http://localhost/api/health'
                '''
            }
        }
    }

    post {
        success {
            echo 'HOMIE STORE deployment successful!'
        }
        failure {
            echo 'Deployment failed. Check the Jenkins console output.'
        }
    }
}
