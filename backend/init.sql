-- Enable pgvector extension for RAG functionality
CREATE EXTENSION IF NOT EXISTS vector;

-- Create enum for task status
CREATE TYPE task_status AS ENUM ('pending', 'processing', 'completed', 'failed');
