# URL Shortener - Bit.ly Clone

A simple URL shortener service built with AWS CDK, Lambda, DynamoDB, and API Gateway.

## Features

- **Shorten URLs**: Convert long URLs into short, manageable links
- **Expand URLs**: Retrieve original URLs from shortened versions
- **Direct Redirect**: Automatically redirect users to original URLs
- **Collision Handling**: Automatically handles hash collisions
- **Duplicate Detection**: Returns existing short URL if long URL already exists

## Architecture

- **AWS Lambda**: Handles URL shortening/expanding logic
- **Amazon DynamoDB**: Stores URL mappings with GSI for reverse lookups
- **API Gateway**: REST API endpoints
- **AWS CDK**: Infrastructure as Code

## API Endpoints

### 1. Shorten URL
```
POST /shorten
Content-Type: application/json

{
  "url": "https://example.com/very/long/url/that/needs/shortening"
}
```

Response:
```json
{
  "short_url": "https://short.ly/abc123",
  "long_url": "https://example.com/very/long/url/that/needs/shortening",
  "short_id": "abc123"
}
```

### 2. Expand URL
```
GET /expand/{short_id}
```

Response:
```json
{
  "long_url": "https://example.com/very/long/url/that/needs/shortening",
  "short_id": "abc123"
}
```

### 3. Direct Redirect
```
GET /{short_id}
```

Returns a 302 redirect to the original URL.

## Setup and Deployment

### Prerequisites

1. AWS CLI configured with appropriate permissions
2. Python 3.11+
3. AWS CDK CLI installed
4. Node.js (for CDK)

### Installation

1. Install CDK CLI:
```bash
npm install -g aws-cdk
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Bootstrap CDK (first time only):
```bash
cdk bootstrap
```

4. Deploy the stack:
```bash
cdk deploy
```

### Testing

After deployment, you'll get an API Gateway URL. You can test the endpoints:

1. **Shorten a URL**:
```bash
curl -X POST https://your-api-url/shorten \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.example.com/very/long/url"}'
```

2. **Expand a URL**:
```bash
curl https://your-api-url/expand/abc123
```

3. **Direct redirect**:
```bash
curl -L https://your-api-url/abc123
```

## How It Works

1. **URL Shortening**: 
   - Takes a long URL and generates a short ID using MD5 hash
   - Stores the mapping in DynamoDB
   - Handles collisions by appending a counter
   - Checks for existing URLs to avoid duplicates

2. **URL Expansion**:
   - Looks up the short ID in DynamoDB
   - Returns the original long URL

3. **Direct Redirect**:
   - Looks up the short ID and returns a 302 redirect

## Customization

- **Base URL**: Change the `BASE_URL` environment variable in the CDK stack
- **Short ID Length**: Modify the `generate_short_id` function in the Lambda code
- **Hash Algorithm**: Change from MD5 to SHA256 or other algorithms for better distribution

## Cleanup

To remove all resources:
```bash
cdk destroy
```

## Cost Considerations

- DynamoDB: Pay-per-request pricing
- Lambda: Pay per invocation and execution time
- API Gateway: Pay per API call
- Estimated cost for moderate usage: $1-5/month

## Security Notes

- CORS is enabled for all origins (modify for production)
- No authentication implemented (add API keys or Cognito for production)
- Consider rate limiting for production use
