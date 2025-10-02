#!/usr/bin/env python3
"""
Script pour uploader les fichiers statiques vers S3
"""
import boto3
import os
import mimetypes
from pathlib import Path
from botocore.exceptions import ClientError

def upload_static_files():
    """Upload les fichiers statiques vers S3"""
    try:
        # Configuration S3
        s3_client = boto3.client(
            's3',
            region_name='eu-west-3',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
        )
        
        bucket_name = 'myrador-static-files-prod'
        static_dir = Path('../frontend/build')
        
        if not static_dir.exists():
            print("❌ Le répertoire static n'existe pas")
            return False
        
        print(f"📁 Upload des fichiers depuis {static_dir} vers S3...")
        
        # Parcourir tous les fichiers
        for file_path in static_dir.rglob('*'):
            if file_path.is_file():
                # Chemin relatif dans S3
                s3_key = str(file_path.relative_to(static_dir))
                
                # Type MIME
                content_type, _ = mimetypes.guess_type(str(file_path))
                if content_type is None:
                    if s3_key.endswith('.js'):
                        content_type = 'application/javascript'
                    elif s3_key.endswith('.css'):
                        content_type = 'text/css'
                    elif s3_key.endswith('.html'):
                        content_type = 'text/html'
                    elif s3_key.endswith('.json'):
                        content_type = 'application/json'
                    else:
                        content_type = 'application/octet-stream'
                
                # Upload du fichier
                print(f"  📤 {s3_key} ({content_type})")
                
                s3_client.upload_file(
                    str(file_path),
                    bucket_name,
                    s3_key,
                    ExtraArgs={
                        'ContentType': content_type,
                        'CacheControl': 'public, max-age=31536000'  # 1 an de cache
                    }
                )
        
        print(f"✅ Upload terminé vers le bucket: {bucket_name}")
        print(f"🌐 URL de base: https://{bucket_name}.s3.eu-west-3.amazonaws.com")
        
        return True
        
    except ClientError as e:
        print(f"❌ Erreur S3: {e}")
        return False
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

if __name__ == "__main__":
    upload_static_files()
