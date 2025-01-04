API Endpoints
=============

This document describes the API endpoints for the project.

General Endpoints
-----------------

.. http:get:: /

   Main page of the application.

   **Response:**
      - 200 OK: Main page HTML.

.. http:get:: /admin/

   Django admin panel.

   **Response:**
      - 200 OK: Admin page.

.. http:post:: /api/ollama/

   API endpoint for processing requests to Ollama.

   **Response:**
      - 200 OK: JSON response.

User Account Endpoints
----------------------

.. http:get:: /accounts/

   Include Django Allauth URLs for account management.

.. http:post:: /accounts/logout/

   Logout endpoint.

   **Response:**
      - 302 Redirect: Redirects to the login page.

.. http:get:: /accounts/profile/

   User profile page.

   **Response:**
      - 200 OK: User profile.

Experiment Planning Endpoints
-----------------------------

.. http:get:: /experiment-planning/start/

   Starts the experiment planning process.

   **Response:**
      - 200 OK: Page to start planning.

.. http:get:: /experiment-planning/feedback/

   Allows users to provide feedback for the experiment planning.

   **Response:**
      - 200 OK: Feedback page.

.. http:get:: /experiment-planning/completed/

   Marks the experiment planning as completed.

   **Response:**
      - 200 OK: Completion page.

Steps in Experiment Planning
-----------------------------

.. http:get:: /experiment-planning/1

   Step 1 of the experiment planning process.

   **Response:**
      - 200 OK: Step 1 page.

.. http:get:: /experiment-planning/2

   Step 2 of the experiment planning process.

   **Response:**
      - 200 OK: Step 2 page.

... (и так далее для каждого шага) ...

.. http:get:: /experiment-planning/17

   Step 17 of the experiment planning process.

   **Response:**
      - 200 OK: Step 17 page.
