# Project Report - ShopSphere

## Abstract
ShopSphere is a web-based online shopping management system with customer and administrator modules, backed by a normalized MySQL database. It demonstrates core DBMS concepts: keys, constraints, joins, views, stored procedures, triggers, indexes and transactions.

## Introduction
E-commerce platforms require reliable data management. This project builds a simplified yet professional shopping system for academic demonstration.

## Problem Statement
Manual or spreadsheet-based shopping management is error-prone. A database-backed system ensures consistency, integrity and reporting.

## Objectives
- Implement customer and admin workflows.
- Demonstrate DBMS concepts through real features.
- Provide a professional, responsive UI.

## Existing System
Manual records; no central database; no reporting.

## Proposed System
Web application with Flask backend and MySQL, role-based access, transactional order processing.

## Hardware Requirements
Any modern laptop with 4 GB RAM.

## Software Requirements
Python 3.11+, MySQL 8.0+, VS Code.

## System Architecture
Browser -> Flask (blueprints) -> MySQL via mysql-connector. Templates rendered with Jinja2.

## Functional Requirements
Customer registration/login, product browsing/search/filter, cart, wishlist, checkout, orders, tracking, profile. Admin dashboard, product/category/inventory/order/customer/payment management, reports.

## Non-Functional Requirements
Responsiveness, security (hashing, RBAC, parameterized SQL, CSRF), maintainability.

## Module Descriptions
- Auth: register, login, logout.
- Customer: home, products, cart, wishlist, checkout, orders, profile.
- Admin: dashboard, products, categories, inventory, orders, customers, payments, reports.

## Database Design
See DATABASE_DESIGN.md.

## Implementation Details
Direct parameterized SQL, Flask blueprints, Bootstrap 5 UI, Chart.js charts.

## Testing
See TEST_REPORT.md.

## Advantages
Real database, transactional integrity, professional UI, academic-friendly code.

## Limitations
Simulated payments, no real gateway, single-server deployment.

## Future Enhancements
Real payment gateway, email notifications, product reviews, advanced search.

## Conclusion
ShopSphere meets all academic DBMS requirements while remaining simple and explainable.