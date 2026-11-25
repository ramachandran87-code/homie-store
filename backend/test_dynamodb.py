from dynamodb import test_connection

if test_connection():
    print("HOMIE STORE database is ready!")