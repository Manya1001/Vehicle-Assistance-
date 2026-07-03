-- Debug service provider login issue
USE vehicle_rescue_system;

-- Check if database exists and is accessible
SHOW DATABASES LIKE 'vehicle_rescue_system';

-- Check if users table exists
SHOW TABLES LIKE 'users';

-- Check table structure
DESCRIBE users;

-- Check all users in database
SELECT id, username, password, role, email FROM users;

-- Specifically check for service providers
SELECT id, username, password, role FROM users WHERE role = 'service_provider';

-- Check if phone column exists (needed for service provider dashboard)
SHOW COLUMNS FROM users LIKE 'phone';

-- If no service provider exists, create one with all required fields
INSERT IGNORE INTO users (username, email, password, role, phone) 
VALUES ('provider1', 'provider@test.com', '123456', 'service_provider', '9876543210');

-- Verify the service provider was created
SELECT * FROM users WHERE username = 'provider1' AND role = 'service_provider';

-- Test the exact login query
SELECT * FROM users WHERE username='provider1' AND password='123456' AND role='service_provider';

COMMIT;
