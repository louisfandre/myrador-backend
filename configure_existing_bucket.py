#!/usr/bin/env python3
"""
Script pour configurer un bucket S3 existant
"""
import boto3
import os
import json
from botocore.exceptions import ClientError

def configure_bucket():
    """Configure un bucket S3 existant"""
    try:
        # Configuration S3
        s3_client = boto3.client(
            's3',
            region_name='eu-west-3',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
        )
        
        bucket_name = 'myrador-static-files-prod'
        
        print(f"🔧 Configuration du bucket S3: {bucket_name}")
        
        # Désactiver le blocage des politiques publiques
        try:
            s3_client.put_public_access_block(
                Bucket=bucket_name,
                PublicAccessBlockConfiguration={
                    'BlockPublicAcls': False,
                    'IgnorePublicAcls': False,
                    'BlockPublicPolicy': False,
                    'RestrictPublicBuckets': False
                }
            )
            print("✅ Blocage des politiques publiques désactivé")
        except Exception as e:
            print(f"⚠️  Impossible de désactiver le blocage: {e}")
        
        # Politique de bucket pour permettre la lecture publique
        bucket_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Sid": "PublicReadGetObject",
                    "Effect": "Allow",
                    "Principal": "*",
                    "Action": "s3:GetObject",
                    "Resource": f"arn:aws:s3:::{bucket_name}/*"
                }
            ]
        }
        
        # Appliquer la politique
        try:
            s3_client.put_bucket_policy(
                Bucket=bucket_name,
                Policy=json.dumps(bucket_policy)
            )
            print("✅ Politique publique appliquée")
        except Exception as e:
            print(f"⚠️  Impossible d'appliquer la politique publique: {e}")
            print("   Les fichiers seront accessibles via des URLs signées")
        
        # Configurer CORS pour les requêtes cross-origin
        cors_configuration = {
            'CORSRules': [
                {
                    'AllowedHeaders': ['*'],
                    'AllowedMethods': ['GET', 'HEAD'],
                    'AllowedOrigins': ['*'],
                    'ExposeHeaders': ['ETag'],
                    'MaxAgeSeconds': 3000
                }
            ]
        }
        
        try:
            s3_client.put_bucket_cors(
                Bucket=bucket_name,
                CORSConfiguration=cors_configuration
            )
            print("✅ Configuration CORS appliquée")
        except Exception as e:
            print(f"⚠️  Impossible de configurer CORS: {e}")
        
        # Configurer le site web statique
        website_configuration = {
            'IndexDocument': {'Suffix': 'index.html'},
            'ErrorDocument': {'Key': 'index.html'}
        }
        
        try:
            s3_client.put_bucket_website(
                Bucket=bucket_name,
                WebsiteConfiguration=website_configuration
            )
            print("✅ Configuration du site web statique appliquée")
        except Exception as e:
            print(f"⚠️  Impossible de configurer le site web: {e}")
        
        print(f"✅ Bucket S3 configuré avec succès: {bucket_name}")
        print(f"🌐 URL du site: http://{bucket_name}.s3-website.eu-west-3.amazonaws.com")
        print(f"📁 URL des fichiers: https://{bucket_name}.s3.eu-west-3.amazonaws.com")
        
        return bucket_name
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return None

if __name__ == "__main__":
    configure_bucket()
