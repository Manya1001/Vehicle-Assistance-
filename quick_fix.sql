-- Quick Fix for Missing Database Columns
-- Run this in your MySQL database

USE vehicle_rescue_system;

-- Add missing columns to requests table
ALTER TABLE requests 
ADD COLUMN IF NOT EXISTS payment_status ENUM('Pending', 'Paid') DEFAULT 'Pending' AFTER cost,
ADD COLUMN IF NOT EXISTS payment_method VARCHAR(50) NULL AFTER payment_status,
ADD COLUMN IF NOT EXISTS paid_at DATETIME NULL AFTER payment_method,
ADD COLUMN IF NOT EXISTS problem_description TEXT NULL AFTER problem;

-- Add missing phone column to users table  
ALTER TABLE users
ADD COLUMN IF NOT EXISTS phone VARCHAR(20) AFTER email;

-- Create feedback table if it doesn't exist
CREATE TABLE IF NOT EXISTS feedback (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    rating INT NOT NULL CHECK (rating >= 1 AND rating <= 5),
    feedback_text TEXT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Update existing completed requests to have payment status
UPDATE requests SET payment_status = 'Pending' WHERE payment_status IS NULL AND status = 'Completed';

COMMIT;
