"""Create sample tables and data for SQL RAG agent testing."""
from sqlalchemy import create_engine, text
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

print(f"Creating Sample Tables and Data")
print("=" * 60)

try:
    engine = create_engine(DATABASE_URL)
    
    with engine.connect() as conn:
        # Create sample tables
        print("\n1. Creating sample tables...")
        
        # Users table
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                role VARCHAR(50),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """))
        conn.commit()
        print("   ✅ Created 'users' table")
        
        # Products table
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS products (
                id SERIAL PRIMARY KEY,
                name VARCHAR(200) NOT NULL,
                category VARCHAR(100),
                price DECIMAL(10, 2),
                stock INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """))
        conn.commit()
        print("   ✅ Created 'products' table")
        
        # Orders table
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS orders (
                id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(id),
                product_id INTEGER REFERENCES products(id),
                quantity INTEGER,
                total_price DECIMAL(10, 2),
                status VARCHAR(50),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """))
        conn.commit()
        print("   ✅ Created 'orders' table")
        
        # Insert sample data
        print("\n2. Inserting sample data...")
        
        # Users
        conn.execute(text("""
            INSERT INTO users (name, email, role) VALUES
            ('John Doe', 'john@example.com', 'admin'),
            ('Jane Smith', 'jane@example.com', 'user'),
            ('Bob Johnson', 'bob@example.com', 'user'),
            ('Alice Williams', 'alice@example.com', 'manager')
            ON CONFLICT (email) DO NOTHING;
        """))
        conn.commit()
        print("   ✅ Inserted users")
        
        # Products
        conn.execute(text("""
            INSERT INTO products (name, category, price, stock) VALUES
            ('Laptop', 'Electronics', 999.99, 50),
            ('Mouse', 'Electronics', 29.99, 200),
            ('Keyboard', 'Electronics', 79.99, 150),
            ('Monitor', 'Electronics', 299.99, 75),
            ('Desk Chair', 'Furniture', 199.99, 30)
            ON CONFLICT DO NOTHING;
        """))
        conn.commit()
        print("   ✅ Inserted products")
        
        # Orders
        conn.execute(text("""
            INSERT INTO orders (user_id, product_id, quantity, total_price, status) VALUES
            (1, 1, 1, 999.99, 'completed'),
            (2, 2, 2, 59.98, 'completed'),
            (3, 3, 1, 79.99, 'pending'),
            (1, 4, 2, 599.98, 'completed'),
            (4, 5, 1, 199.99, 'shipped')
            ON CONFLICT DO NOTHING;
        """))
        conn.commit()
        print("   ✅ Inserted orders")
        
        # Verify data
        print("\n3. Verifying data...")
        
        result = conn.execute(text("SELECT COUNT(*) FROM users;"))
        user_count = result.fetchone()[0]
        print(f"   Users: {user_count}")
        
        result = conn.execute(text("SELECT COUNT(*) FROM products;"))
        product_count = result.fetchone()[0]
        print(f"   Products: {product_count}")
        
        result = conn.execute(text("SELECT COUNT(*) FROM orders;"))
        order_count = result.fetchone()[0]
        print(f"   Orders: {order_count}")
    
    print("\n✅ Sample database setup complete!")
    print("\n📝 Test Queries for Frontend:")
    print("   - 'How many users are in the database?'")
    print("   - 'List all products'")
    print("   - 'Show me all orders'")
    print("   - 'What is the total revenue from completed orders?'")
    print("   - 'How many products are in the Electronics category?'")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
