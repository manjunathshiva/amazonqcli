from aws_cdk import (
    Stack,
    aws_lambda as _lambda,
    aws_apigateway as apigateway,
    aws_dynamodb as dynamodb,
    Duration,
    RemovalPolicy,
)
from constructs import Construct


class UrlShortenerStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # DynamoDB table to store URL mappings
        url_table = dynamodb.Table(
            self, "UrlMappingTable",
            table_name="url-shortener-mappings",
            partition_key=dynamodb.Attribute(
                name="short_id",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,  # For demo purposes
        )

        # Add GSI for reverse lookup (long URL to short URL)
        url_table.add_global_secondary_index(
            index_name="long-url-index",
            partition_key=dynamodb.Attribute(
                name="long_url",
                type=dynamodb.AttributeType.STRING
            ),
            projection_type=dynamodb.ProjectionType.ALL
        )

        # Lambda function for URL shortening/expanding
        url_shortener_lambda = _lambda.Function(
            self, "UrlShortenerFunction",
            runtime=_lambda.Runtime.PYTHON_3_11,
            handler="url_shortener.lambda_handler",
            code=_lambda.Code.from_asset("lambda"),
            timeout=Duration.seconds(30),
            environment={
                "TABLE_NAME": url_table.table_name,
                "BASE_URL": "https://short.ly/"  # You can customize this
            }
        )

        # Grant Lambda permissions to read/write to DynamoDB
        url_table.grant_read_write_data(url_shortener_lambda)

        # API Gateway
        api = apigateway.RestApi(
            self, "UrlShortenerApi",
            rest_api_name="URL Shortener Service",
            description="This service shortens and expands URLs",
            default_cors_preflight_options=apigateway.CorsOptions(
                allow_origins=apigateway.Cors.ALL_ORIGINS,
                allow_methods=apigateway.Cors.ALL_METHODS,
                allow_headers=["Content-Type", "X-Amz-Date", "Authorization", "X-Api-Key"]
            )
        )

        # Lambda integration
        lambda_integration = apigateway.LambdaIntegration(url_shortener_lambda)

        # API endpoints
        # POST /shorten - to shorten a URL
        shorten_resource = api.root.add_resource("shorten")
        shorten_resource.add_method("POST", lambda_integration)

        # GET /expand/{short_id} - to expand a short URL
        expand_resource = api.root.add_resource("expand")
        expand_id_resource = expand_resource.add_resource("{short_id}")
        expand_id_resource.add_method("GET", lambda_integration)

        # GET /{short_id} - direct redirect (optional)
        short_id_resource = api.root.add_resource("{short_id}")
        short_id_resource.add_method("GET", lambda_integration)

        # Output the API URL
        from aws_cdk import CfnOutput
        CfnOutput(self, "ApiUrl", value=api.url, description="URL of the API Gateway")
