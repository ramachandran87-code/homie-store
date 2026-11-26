# 🏠 HOMIE STORE – E-Commerce Website with DevOps CI/CD Pipeline

## 📌 Project Overview

HOMIE STORE is a full-stack e-commerce web application developed for purchasing home decoration products.

This project demonstrates the implementation of DevOps practices using AWS cloud infrastructure, Docker containerization, GitHub version control, and Jenkins CI/CD automation.

The application uses a React frontend, Python Flask backend, AWS DynamoDB for product data, and Amazon S3 for product images.

## 🚀 Technologies Used

| Category | Technologies |
|---|---|
| Frontend | React.js, Vite, HTML, CSS, JavaScript |
| Backend | Python, Flask, Flask-CORS |
| Database | AWS DynamoDB |
| Storage | Amazon S3 |
| Cloud Platform | AWS EC2 |
| Containerization | Docker, Docker Compose |
| CI/CD | Jenkins |
| Version Control | Git, GitHub |
| Operating System | Ubuntu Linux |
| Web Server | Nginx |

## 🏗️ Project Architecture

```text
                 Developer
                     |
                     v
                  GitHub
                     |
                     v
                  Jenkins
                     |
              CI/CD Pipeline
                     |
              SSH Deployment
                     |
                     v
                AWS EC2
                     |
              Docker Containers
                /         \
               /           \
        React Frontend   Flask Backend
             |                |
           Nginx          AWS Services
                              |
                    +---------+---------+
                    |                   |
                    v                   v
                 DynamoDB              S3
              Product Data         Product Images
```

## ☁️ AWS Services

- **Amazon EC2:** Hosts the application and Jenkins deployment infrastructure.
- **Amazon DynamoDB:** Stores and manages product information.
- **Amazon S3:** Stores product images securely.
- **IAM:** Provides AWS access permissions to application resources.

## 🐳 Docker Implementation

- Created separate Dockerfiles for frontend and backend.
- Built Docker images for application components.
- Used Docker Compose to manage application containers.
- Configured container ports and application communication.
- Used Nginx to serve the frontend application.

## ⚙️ Jenkins CI/CD Pipeline

Implemented an automated CI/CD pipeline using Jenkins.

Pipeline workflow:

1. Developer pushes code to GitHub.
2. Jenkins retrieves the latest source code.
3. Pipeline executes the configured build and deployment stages.
4. Docker images are built.
5. Application deployment is performed on the AWS EC2 application server through SSH.
6. Docker containers are started and the application is deployed.

## 💻 Project Features

- Home decoration product listings.
- React-based user interface.
- Flask REST API.
- DynamoDB product integration.
- Secure product image storage using Amazon S3.
- Docker-based application deployment.
- Automated Jenkins CI/CD deployment.

## 📂 Project Structure

```text
homie-store/
│
├── backend/
│   ├── app.py
│   ├── dynamodb.py
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── Dockerfile
│   └── package.json
│
├── docker-compose.yml
├── Jenkinsfile
├── .gitignore
└── README.md
```

## 🎯 Learning Outcomes

- Hands-on experience with AWS cloud infrastructure.
- Configuring and managing Ubuntu EC2 instances.
- Docker image creation and container management.
- Jenkins CI/CD pipeline implementation.
- Git and GitHub version control.
- AWS DynamoDB and S3 integration.
- Automated application deployment.

## 👨‍💻 Developed By

**Ramachandran**

GitHub: [@ramachandran87](https://github.com/ramachandran87)

Project: HOMIE STORE

**Domain:** Cloud & DevOps Engineering
