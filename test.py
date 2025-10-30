from pymongo import MongoClient
import sys

# Your connection string here
MONGO_URI = "mongodb+srv://admin:nikhil@cluster0.g7sd3.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"

try:
    print("🔄 Testing MongoDB connection...")
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    
    # Force connection
    client.admin.command('ismaster')
    
    print("✅ SUCCESS! MongoDB connection working!")
    print(f"✅ Server Info: {client.server_info()['version']}")
    
    # List databases
    databases = client.list_database_names()
    print(f"✅ Available databases: {databases}")
    
    client.close()
    
except Exception as e:
    print(f"❌ ERROR: Connection failed!")
    print(f"❌ Details: {str(e)}")
    sys.exit(1)
