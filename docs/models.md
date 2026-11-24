# What is People?

People is a self-care mailbox management application built with Django and React.

# Models overview

The following graph represents the application's models and their relationships:

```mermaid
erDiagram
  %% Models

  Contact {
    UUID id PK
    Contact base
    User owner
    string full_name
    string short_name
    json data
    DateTime created_at
    DateTime updated_at
  }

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


  %% Relations
  User ||--o{ Contact : "owns"
  Contact ||--o{ User : "profile for"
  Identity ||--o{ User : "connects"
  Contact }o--|| Contact : "overrides"
```
