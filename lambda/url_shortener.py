import json
import boto3
import hashlib
import base64
import os
from urllib.parse import urlparse
from botocore.exceptions import ClientError

# Initialize DynamoDB client
dynamodb = boto3.resource('dynamodb')
table_name = os.environ['TABLE_NAME']
base_url = os.environ.get('BASE_URL', 'https://short.ly/')
table = dynamodb.Table(table_name)

def generate_short_id(long_url):
    """Generate a short ID from the long URL using hash"""
    # Create a hash of the URL
    hash_object = hashlib.md5(long_url.encode())
    hash_hex = hash_object.hexdigest()
    
    # Take first 8 characters and encode to base64 for shorter ID
    short_bytes = bytes.fromhex(hash_hex[:8])
    short_id = base64.urlsafe_b64encode(short_bytes).decode('utf-8').rstrip('=')
    
    return short_id[:6]  # Return first 6 characters

def is_valid_url(url):
    """Validate if the provided string is a valid URL"""
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except:
        return False

def shorten_url(long_url):
    """Shorten a long URL"""
    if not is_valid_url(long_url):
        return {
            'statusCode': 400,
            'body': json.dumps({'error': 'Invalid URL provided'})
        }
    
    # Check if URL already exists
    try:
        response = table.query(
            IndexName='long-url-index',
            KeyConditionExpression='long_url = :long_url',
            ExpressionAttributeValues={':long_url': long_url}
        )
        
        if response['Items']:
            # URL already exists, return existing short URL
            existing_item = response['Items'][0]
            short_url = base_url + existing_item['short_id']
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'short_url': short_url,
                    'long_url': long_url,
                    'message': 'URL already exists'
                })
            }
    except ClientError as e:
        print(f"Error querying existing URL: {e}")
    
    # Generate new short ID
    short_id = generate_short_id(long_url)
    
    # Handle collision by appending counter
    counter = 0
    original_short_id = short_id
    while True:
        try:
            # Try to put item with condition that short_id doesn't exist
            table.put_item(
                Item={
                    'short_id': short_id,
                    'long_url': long_url
                },
                ConditionExpression='attribute_not_exists(short_id)'
            )
            break
        except ClientError as e:
            if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
                # Short ID already exists, try with counter
                counter += 1
                short_id = f"{original_short_id}{counter}"
            else:
                return {
                    'statusCode': 500,
                    'body': json.dumps({'error': 'Failed to create short URL'})
                }
    
    short_url = base_url + short_id
    
    return {
        'statusCode': 200,
        'body': json.dumps({
            'short_url': short_url,
            'long_url': long_url,
            'short_id': short_id
        })
    }

def expand_url(short_id):
    """Expand a short URL to get the original long URL"""
    try:
        response = table.get_item(Key={'short_id': short_id})
        
        if 'Item' not in response:
            return {
                'statusCode': 404,
                'body': json.dumps({'error': 'Short URL not found'})
            }
        
        long_url = response['Item']['long_url']
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'long_url': long_url,
                'short_id': short_id
            })
        }
        
    except ClientError as e:
        print(f"Error retrieving URL: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Failed to retrieve URL'})
        }

def redirect_url(short_id):
    """Redirect to the original URL"""
    try:
        response = table.get_item(Key={'short_id': short_id})
        
        if 'Item' not in response:
            return {
                'statusCode': 404,
                'body': json.dumps({'error': 'Short URL not found'})
            }
        
        long_url = response['Item']['long_url']
        
        return {
            'statusCode': 302,
            'headers': {
                'Location': long_url
            },
            'body': ''
        }
        
    except ClientError as e:
        print(f"Error retrieving URL: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Failed to retrieve URL'})
        }

def lambda_handler(event, context):
    """Main Lambda handler"""
    
    # Add CORS headers
    cors_headers = {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': 'Content-Type,X-Amz-Date,Authorization,X-Api-Key',
        'Access-Control-Allow-Methods': 'GET,POST,OPTIONS'
    }
    
    try:
        http_method = event['httpMethod']
        path = event['path']
        
        print(f"Method: {http_method}, Path: {path}")
        
        if http_method == 'POST' and path == '/shorten':
            # Shorten URL
            body = json.loads(event['body'])
            long_url = body.get('url')
            
            if not long_url:
                response = {
                    'statusCode': 400,
                    'body': json.dumps({'error': 'URL is required'})
                }
            else:
                response = shorten_url(long_url)
            
        elif http_method == 'GET' and path.startswith('/expand/'):
            # Expand URL
            short_id = path.split('/')[-1]
            response = expand_url(short_id)
            
        elif http_method == 'GET' and len(path.split('/')) == 2:
            # Direct redirect
            short_id = path.split('/')[-1]
            response = redirect_url(short_id)
            
        else:
            response = {
                'statusCode': 404,
                'body': json.dumps({'error': 'Endpoint not found'})
            }
        
        # Add CORS headers to response
        if 'headers' not in response:
            response['headers'] = {}
        response['headers'].update(cors_headers)
        
        return response
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            'statusCode': 500,
            'headers': cors_headers,
            'body': json.dumps({'error': 'Internal server error'})
        }
