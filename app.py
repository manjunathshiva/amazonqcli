#!/usr/bin/env python3
import aws_cdk as cdk
from url_shortener.url_shortener_stack import UrlShortenerStack

app = cdk.App()
UrlShortenerStack(app, "UrlShortenerStack")

app.synth()
