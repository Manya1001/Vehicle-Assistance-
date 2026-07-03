-- Database Schema Update for Vehicle Assistance System
-- Run this script to update your existing database

-- Add phone column to users table (for service provider contact)
ALTER TABLE users ADD COLUMN phone VARCHAR(20) AFTER email;

-- Update requests table to support payment tracking and timestamps
ALTER TABLE requests 
ADD COLUMN started_at DATETIME NULL AFTER status,
ADD COLUMN completed_at DATETIME NULL AFTER started_at,
ADD COLUMN payment_status ENUM('Pending', 'Paid') DEFAULT 'Pending' AFTER cost,
ADD COLUMN payment_method VARCHAR(50) NULL AFTER payment_status,
ADD COLUMN paid_at DATETIME NULL AFTER payment_method;

-- Create feedback table
CREATE TABLE IF NOT EXISTS feedback (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    request_id INT NULL,
    rating INT NOT NULL CHECK (rating >= 1 AND rating <= 5),
    feedback_text TEXT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (request_id) REFERENCES requests(id) ON DELETE SET NULL
);

-- Create service_providers table (optional - for more detailed provider management)
CREATE TABLE IF NOT EXISTS service_providers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    provider_name VARCHAR(100) NOT NULL,
    specialization VARCHAR(200) NULL,
    experience_years INT DEFAULT 0,
    rating DECIMAL(3,2) DEFAULT 0.00,
    total_jobs INT DEFAULT 0,
    is_available BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Insert sample service provider if needed
-- This assumes you have a user with role 'service_provider'
-- INSERT INTO service_providers (user_id, provider_name, specialization) 
-- VALUES (2, 'John Doe', 'General Vehicle Repair');

-- Update existing requests to have default payment status
UPDATE requests SET payment_status = 'Pending' WHERE payment_status IS NULL;

-- Create indexes for better performance
CREATE INDEX idx_requests_user_status ON requests(user_id, status);
CREATE INDEX idx_requests_payment_status ON requests(payment_status);
CREATE INDEX idx_feedback_user ON feedback(user_id);
CREATE INDEX idx_feedback_rating ON feedback(rating);

-- Add trigger to automatically update completed_at when status changes to 'Completed'
DELIMITER //
CREATE TRIGGER before_request_update 
BEFORE UPDATE ON requests
FOR EACH ROW
BEGIN
    IF NEW.status = 'Completed' AND OLD.status != 'Completed' THEN
        SET NEW.completed_at = CURRENT_TIMESTAMP;
    END IF;
    
    IF NEW.status = 'In Progress' AND OLD.status != 'In Progress' THEN
        SET NEW.started_at = CURRENT_TIMESTAMP;
    END IF;
END//
DELIMITER ;

-- Add trigger to automatically update paid_at when payment_status changes to 'Paid'
DELIMITER //
CREATE TRIGGER before_payment_update 
BEFORE UPDATE ON requests
FOR EACH ROW
BEGIN
    IF NEW.payment_status = 'Paid' AND OLD.payment_status != 'Paid' THEN
        SET NEW.paid_at = CURRENT_TIMESTAMP;
    END IF;
END//
DELIMITER ;

-- View for completed but unpaid requests
CREATE VIEW unpaid_completed_requests AS
SELECT 
    r.id,
    r.user_id,
    u.username,
    u.email,
    u.phone,
    r.problem,
    r.cost,
    r.completed_at
FROM requests r
JOIN users u ON r.user_id = u.id
WHERE r.status = 'Completed' 
  AND r.payment_status = 'Pending'
ORDER BY r.completed_at DESC;

-- View for provider statistics
CREATE VIEW provider_stats AS
SELECT 
    u.id as user_id,
    u.username,
    COUNT(r.id) as total_requests,
    COUNT(CASE WHEN r.status = 'Completed' THEN 1 END) as completed_requests,
    AVG(f.rating) as average_rating,
    SUM(CASE WHEN r.payment_status = 'Paid' THEN r.cost ELSE 0 END) as total_revenue
FROM users u
LEFT JOIN requests r ON u.id = r.user_id
LEFT JOIN feedback f ON u.id = f.user_id
WHERE u.role = 'service_provider'
GROUP BY u.id, u.username;

-- Sample data for testing (optional)
-- INSERT INTO feedback (user_id, rating, feedback_text) VALUES (1, 5, 'Excellent service!');
-- INSERT INTO feedback (user_id, rating, feedback_text) VALUES (1, 4, 'Good response time.');

COMMIT;
