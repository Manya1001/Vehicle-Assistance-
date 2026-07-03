-- Test and fix service provider login
USE vehicle_rescue_system;

-- Check current users
SELECT id, username, password, role FROM users WHERE role = 'service_provider';

-- If no service providers, create one
INSERT IGNORE INTO users (username, email, password, role) 
VALUES ('provider1', 'provider@test.com', '123456', 'service_provider');

-- Verify the user was created
SELECT * FROM users WHERE username = 'provider1' AND role = 'service_provider';

COMMIT;
