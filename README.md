# Restaurant Live Table Order & Billing System

A full-stack Django application for managing restaurant dine-in operations, including live table occupancy, order handling, billing, and role-based access control.

The system is designed to reflect real-world restaurant workflows with clear separation of responsibilities between waiters, cashiers, kitchen staff, and managers.

## Project Structure

- **restaurant/**: Core application containing models, views, permissions, and business logic for tables, orders, billing, and notifications.
- **templates/**: Role-specific dashboards and views built using Django templates and Bootstrap 5.
- **Database**: SQLite is used by default for simplicity and ease of local setup.

## Core Features

### 1. Table Management
Live dashboard showing table states:
- **Available**
- **Occupied**
- **Bill Requested**
- **Closed**

Tables automatically transition state based on order and billing actions.

### 2. Order Management
- Waiters can create, update, and modify orders assigned to a table.
- Orders remain editable until billing is initiated, allowing:
    - Item cancellations
    - Replacement of incorrect or unsatisfactory dishes
    - Addition of new items while customers are dining
- Kitchen staff can mark individual order items as served.
- Order updates automatically reflect in the kitchen dashboard and notifications.

### 3. Billing System
- Cashiers can generate bills for a table.
- Automatic tax calculation (flat 10%).
- Marking a bill as paid automatically releases the table for reuse.

### 4. Role-Based Access Control
- **Waiter**:
    - Create and manage orders
    - View kitchen status
- **Cashier**:
    - Generate bills
    - Process payments
- **Manager / Admin**:
    - View reports
    - Full administrative access

Strict role checks are enforced at the view and template level.

### Notification / Background Process
- Implemented a database-backed in-app notification system for kitchen staff.
- When an order is created or updated by a waiter, a **Notification** record is generated targeting the **Kitchen** role.
- Kitchen users see unread notifications in their dashboard, enabling near real-time awareness of new or updated orders.
- This event-driven approach demonstrates background system behavior without introducing external dependencies.
- Email delivery can be added using Django’s email backend, but in-app notifications were intentionally chosen to keep the system self-contained for this assignment.

## Setup Instructions

### Prerequisites
- Python 3.8+
- pip

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository_url>
   cd restaurant-pos-django
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   
   # Windows
   .\venv\Scripts\activate
   
   # Linux / macOS
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Apply migrations**
   ```bash
   python manage.py migrate
   ```

5. **Seed demo data** (Creates users, tables, and menu items)
   ```bash
   python manage.py seed_data
   ```

6. **Run the development server**
   ```bash
   python manage.py runserver
   ```
   Access the application at: `http://127.0.0.1:8000/`

## Demo Login Credentials

| Role | Username | Password |
| :--- | :--- | :--- |
| **Admin / Manager** | `admin` | `admin` |
| **Manager** | `manager` | `manager123` |
| **Waiter** | `waiter` | `waiter123` |
| **Cashier** | `cashier` | `cashier123` |

## Architecture & Design Decisions

- Follows **Django’s MVT architecture** for clarity and maintainability.
- **Function-based views** were chosen to keep business logic explicit and easy to trace.
- Role checks are enforced using **view decorators** and **custom template tags** to prevent unauthorized access.
- Billing logic is isolated to avoid duplicate billing and inconsistent table states.
- Notifications are event-driven and database-backed to demonstrate background workflows without added infrastructure.

## Assumptions

- A table can have only one active session at a time.
- Completing payment closes the current session and resets the table to available.
- Tax is a flat 10% applied at bill generation time.
- Real-time kitchen updates are implemented via in-app notifications rather than push or email services.

## Notes

- The project is intentionally kept monolithic to focus on correctness, clarity, and business logic.
- The architecture allows easy extension to REST APIs, WebSockets, or asynchronous task queues if required.