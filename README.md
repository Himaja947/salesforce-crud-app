# Salesforce CRUD Web Application

A web application that performs Create, Read, Update, and Delete (CRUD)
operations on Salesforce standard objects using Salesforce OAuth 2.0
authentication and the Salesforce REST API.

This project was developed as part of the **Associate Software Engineer
Assignment**.

---

## Project Overview

The application provides a central web interface where users can select
Salesforce standard objects and manage their records without using the
native Salesforce interface.

The application supports the following Salesforce standard objects:

- Account
- Opportunity
- Lead
- Contact
- Case

Users can log in using Salesforce OAuth 2.0, select an object, view records,
create new records, view individual records, edit existing records, and
delete records.

---

## Features

- Salesforce OAuth 2.0 authentication
- Salesforce External Client App integration
- Login with Salesforce
- Logout
- Central Salesforce object dropdown
- Support for five Salesforce standard objects
- Dynamic object fields
- Dynamic record table
- Create records
- Read/View records
- Update/Edit records
- Delete records
- 20 records loaded at a time
- Infinite scroll pagination
- Automatically loads the next 20 records when scrolling
- Salesforce REST API integration
- FastAPI backend
- Responsive web interface
- Error handling
- Swagger API documentation

---

## Supported Salesforce Objects

The application supports:

### 1. Account

Fields include:

- Id
- Name
- Phone
- Industry
- Website
- Type

### 2. Opportunity

Fields include:

- Id
- Name
- Amount
- Stage
- Close Date
- Probability

### 3. Lead

Fields include:

- Id
- First Name
- Last Name
- Company
- Email
- Phone
- Status

### 4. Contact

Fields include:

- Id
- First Name
- Last Name
- Email
- Phone
- Title
- Department

### 5. Case

Fields include:

- Id
- Case Number
- Subject
- Status
- Priority
- Origin
- Description

---

## Technology Stack

### Frontend

- HTML5
- CSS3
- JavaScript

### Backend

- Python
- FastAPI
- Uvicorn
- Requests

### Salesforce

- Salesforce Developer Org
- Salesforce External Client App
- OAuth 2.0
- Salesforce REST API
- SOQL

---

## Application Architecture

```text
                    Web Browser
                         |
                         |
                    Frontend UI
                 HTML / CSS / JS
                         |
                         |
                  FastAPI Backend
                         |
              -----------------------
              |                     |
              | OAuth 2.0           |
              |                     |
              v                     |
       Salesforce Authorization     |
                                     |
              Salesforce REST API    |
                         |           |
                         v           |
              Salesforce Developer Org
                         |
        -------------------------------------
        |          |          |       |      |
     Account  Opportunity   Lead   Contact  Case