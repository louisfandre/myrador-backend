import boto3
from botocore.exceptions import ClientError
import os
from typing import Optional

class S3Service:
    def __init__(self):
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
            region_name=os.getenv('AWS_REGION', 'eu-west-3')
        )
        self.bucket_name = os.getenv('S3_BUCKET_NAME')
    
    async def upload_file(self, file_path: str, s3_key: str) -> str:
        """Upload un fichier vers S3 et retourne l'URL"""
        try:
            self.s3_client.upload_file(file_path, self.bucket_name, s3_key)
            return f"https://{self.bucket_name}.s3.{os.getenv('AWS_REGION')}.amazonaws.com/{s3_key}"
        except ClientError as e:
            raise Exception(f"Erreur lors de l'upload S3: {e}")
    
    async def delete_file(self, s3_key: str) -> bool:
        """Supprime un fichier de S3"""
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=s3_key)
            return True
        except ClientError as e:
            raise Exception(f"Erreur lors de la suppression S3: {e}")
    
    async def generate_presigned_url(self, s3_key: str, expiration: int = 3600) -> str:
        """Génère une URL signée pour télécharger le fichier"""
        try:
            response = self.s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': s3_key},
                ExpiresIn=expiration
            )
            return response
        except ClientError as e:
            raise Exception(f"Erreur lors de la génération de l'URL: {e}")
    
    async def download_file(self, s3_key: str) -> bytes:
        """Télécharge un fichier depuis S3"""
        try:
            response = self.s3_client.get_object(Bucket=self.bucket_name, Key=s3_key)
            return response['Body'].read()
        except ClientError as e:
            raise Exception(f"Erreur lors du téléchargement S3: {e}")

# Instance globale
s3_service = S3Service()