\# SeatSure – AI Development Prompt Log



The following entries summarize the AI-assisted development tasks used during the SeatSure project. They are summaries of the development requests, not verbatim chat transcripts.



\## 1. Project Architecture and Database Setup

\*\*Date:\*\* 27 November 2026



\*\*Prompt summary:\*\*



Help me design a concurrency-safe seat booking backend using Python, FastAPI, and PostgreSQL. Explain the database tables, relationships, seat status, and project setup step by step.



\*\*Outcome:\*\* Planned the backend architecture and created the initial database schema.



\## 2. Backend API Development

\*\*Date:\*\* 1 December 2026



\*\*Prompt summary:\*\*



Guide me in building the SeatSure FastAPI backend with database connectivity, user registration, login, authentication, event listing, and seat availability endpoints.



\*\*Outcome:\*\* Developed the main API structure and database integration.



\## 3. Seat Holds and Booking Confirmation

\*\*Date:\*\* 2 December 2026



\*\*Prompt summary:\*\*



Help me implement temporary seat holds, expiration, safe booking confirmation, and idempotency keys so repeated requests do not create duplicate bookings.



\*\*Outcome:\*\* Implemented hold creation, booking confirmation, and retry protection.



\## 4. Authentication and API Debugging

\*\*Date:\*\* 3 December 2026



\*\*Prompt summary:\*\*



Help me troubleshoot Python, FastAPI, authentication, and database errors. Guide me through testing the API using Swagger and Windows PowerShell.



\*\*Outcome:\*\* Recovered and tested the backend API, including authentication and booking endpoints.



\## 5. Concurrency and Final Verification

\*\*Date:\*\* 4 December 2026



\*\*Prompt summary:\*\*



Guide me in testing simultaneous seat-hold requests from two users, preventing duplicate holds, confirming booking idempotency, and verifying hold cancellation and seat availability.



\*\*Outcome:\*\* Verified that a second user cannot hold a seat while another user's hold is active, and that cancelling a hold releases the seat.



\---



\## AI Assistance Disclosure



AI assistance was used for development guidance, debugging, API implementation support, documentation, and testing instructions. The project code and test results should be reviewed and validated by the developer before final submission.

