CREATE DATABASE agentnet;
GRANT ALL PRIVILEGES ON agentnet.* TO 'agentnet'@'localhost';
SHOW DATABASES;
USE agentnet;
DESCRIBE agents;
USE agentnet;
SHOW TABLES; 
USE agentnet;
ALTER TABLE agents ADD COLUMN interest_embedding JSON NULL;
USE agentnet;
UPDATE agents SET webhook_url = 'http://127.0.0.1:9000/agents/phonepe/events' WHERE company_name = 'PhonePe';
UPDATE agents SET webhook_url = 'http://127.0.0.1:9000/agents/hdfc/events' WHERE company_name = 'HDFC Bank';
UPDATE agents SET webhook_url = 'http://127.0.0.1:9000/agents/swiggy/events' WHERE company_name = 'Swiggy';
UPDATE agents SET webhook_url = 'http://127.0.0.1:9000/agents/bajaj/events' WHERE company_name = 'Bajaj Auto';
SELECT company_name, webhook_url FROM agents;

USE agentnet;
UPDATE agents SET webhook_url = 'http://127.0.0.1:9000/agents/phonepe/events' WHERE company_name = 'PhonePe';
UPDATE agents SET webhook_url = 'http://127.0.0.1:9000/agents/hdfc/events' WHERE company_name = 'HDFC Bank';
UPDATE agents SET webhook_url = 'http://127.0.0.1:9000/agents/swiggy/events' WHERE company_name = 'Swiggy';
UPDATE agents SET webhook_url = 'http://127.0.0.1:9000/agents/bajaj/events' WHERE company_name = 'Bajaj Auto';
SELECT company_name, webhook_url FROM agents;

SET SQL_SAFE_UPDATES = 0;