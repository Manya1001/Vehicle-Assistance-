@echo off
echo Updating database schema for Vehicle Assistance System...
echo.

echo Connecting to MySQL...
mysql -u root -p vehicle_rescue_system < quick_fix.sql

echo.
echo Database update completed!
echo.
pause
