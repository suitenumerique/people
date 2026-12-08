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
    string language
    string timezone
    boolean is_device
    boolean is_staff
    boolean is_active
    boolean can_register_domains
    DateTime created_at
    DateTime updated_at
  }

  MailDomain {
    UUID id PK
    string name
    Organisation organisation
    string slug
    string status
    json support_email
    json last_check_details
  }

  MailDomainAccess {
    User user
    Domain domain
    string role
  }

  Mailbox {
    string first_name
    string last_name
    string local_part
    Domain domain
    string secondary_email
    string status
  }

  Alias {
    string local_part
    string destination
    Domain domain
  }

  %% Relations
  User ||--o{ MailDomainAccess : "has"
  MailDomain ||--o{ MailDomainAccess : ""
  MailDomain ||--o{ Mailbox : ""
  MailDomain ||--o{ Alias : ""
```
