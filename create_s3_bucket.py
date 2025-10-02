#!/usr/bin/env python3
"""
Script pour créer un bucket S3 pour les fichiers statiques
"""
import boto3
import os
from botocore.exceptions import ClientError

def create_static_bucket():
    """Crée un bucket S3 pour les fichiers statiques"""
    try:
        # Configuration S3
        s3_client = boto3.client(
            's3',
            region_name='eu-west-3',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
        )
        
        bucket_name = 'myrador-static-files-prod'
        
        # Créer le bucket
        print(f"Création du bucket S3: {bucket_name}")
        s3_client.create_bucket(
            Bucket=bucket_name,
            CreateBucketConfiguration={'LocationConstraint': 'eu-west-3'}
        )
        
        # Configurer les permissions pour le public read
        print("Configuration des permissions...")
        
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
        
        s3_client.put_bucket_cors(
            Bucket=bucket_name,
            CORSConfiguration=cors_configuration
        )
        
        # Configurer le site web statique
        website_configuration = {
            'IndexDocument': {'Suffix': 'index.html'},
            'ErrorDocument': {'Key': 'index.html'}
        }
        
        s3_client.put_bucket_website(
            Bucket=bucket_name,
            WebsiteConfiguration=website_configuration
        )
        
        print(f"✅ Bucket S3 créé avec succès: {bucket_name}")
        print(f"🌐 URL du site: http://{bucket_name}.s3-website.eu-west-3.amazonaws.com")
        print(f"📁 URL des fichiers: https://{bucket_name}.s3.eu-west-3.amazonaws.com")
        
        return bucket_name
        
    except ClientError as e:
        if e.response['Error']['Code'] == 'BucketAlreadyExists':
            print(f"⚠️  Le bucket {bucket_name} existe déjà")
            return bucket_name
        elif e.response['Error']['Code'] == 'BucketAlreadyOwnedByYou':
            print(f"✅ Le bucket {bucket_name} existe déjà et vous en êtes propriétaire")
            return bucket_name
        else:
            print(f"❌ Erreur lors de la création du bucket: {e}")
            return None
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return None

if __name__ == "__main__":
    import json
    create_static_bucket()
