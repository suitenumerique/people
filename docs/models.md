# What is People?

People is a self-care mailbox management application built with Django and React.

## Users 

The system identifies Dave through the `sub` associated with his OIDC session.
The OIDC should also provide his email address.

Note: as some Identity Providers do not provide a constant `sub`, the system should be able to
fallback to the email address to find it the user is already in the database.

When Dave logs in for the first time, the system checks if he is already in the database. If not a new user is created for him.

Users needs to be linked to an Organization (see [organizations.md](./organizations.md)).

# Models overview

The following graph represents the application's models and their relationships:

```mermaid
erDiagram
  %% Models

  User {
    UUID id PK
    Contact profile_contact
    string language
    string timezone
    boolean is_device
    boolean is_staff
    boolean is_active
    DateTime created_at
    DateTime updated_at
  }
```
