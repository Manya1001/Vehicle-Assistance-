-- Check and fix service provider login issues
USE vehicle_rescue_system;

-- Check if phone column exists
DESCRIBE users;

-- If phone column doesn't exist, add it
ALTER TABLE users
ADD COLUMN IF NOT EXISTS phone VARCHAR(20) AFTER email;

-- Check if you have any service providers
SELECT * FROM users WHERE role = 'service_provider';

-- Test service provider login with sample data if needed
-- INSERT INTO users (username, email, password, role) 
-- VALUES ('provider1', 'provider@test.com', '123456', 'service_provider');

COMMIT;
