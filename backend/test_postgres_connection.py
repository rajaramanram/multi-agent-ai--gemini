"""Test PostgreSQL connection for SQL RAG agent."""
import asyncio
from sqlalchemy import create_engine, text
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

print(f"Testing PostgreSQL Connection")
print("=" * 60)
print(f"Database URL: {DATABASE_URL}")
print("=" * 60)

try:
    # Create engine
    print("\n1. Creating database engine...")
    engine = create_engine(DATABASE_URL)
    
    # Test connection
    print("2. Testing connection...")
    with engine.connect() as conn:
        result = conn.execute(text("SELECT version();"))
        version = result.fetchone()[0]
        print(f"   ✅ Connected successfully!")
        print(f"   PostgreSQL version: {version[:50]}...")
        
        # List tables
        print("\n3. Listing tables...")
        result = conn.execute(text("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """))
        tables = result.fetchall()
        
        if tables:
            print(f"   Found {len(tables)} tables:")
            for table in tables:
                print(f"   - {table[0]}")
        else:
            print("   ⚠️  No tables found in database")
            print("   You may need to run migrations or create tables")
        
        # Get database size
        print("\n4. Database info...")
        result = conn.execute(text("""
            SELECT pg_database.datname, 
                   pg_size_pretty(pg_database_size(pg_database.datname)) AS size
            FROM pg_database
            WHERE datname = current_database();
        """))
        db_info = result.fetchone()
        print(f"   Database: {db_info[0]}")
        print(f"   Size: {db_info[1]}")
    
    print("\n✅ PostgreSQL connection test successful!")
    print("\nSQL RAG Agent is ready to use!")
    
except Exception as e:
    print(f"\n❌ Connection failed: {e}")
    print("\nTroubleshooting:")
    print("1. Check if Docker PostgreSQL is running:")
    print("   docker ps | grep postgres")
    print("\n2. Start PostgreSQL if not running:")
    print("   docker-compose up -d postgres")
    print("\n3. Verify DATABASE_URL in .env file")
    print(f"   Current: {DATABASE_URL}")

print("\n" + "=" * 60)
