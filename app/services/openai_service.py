import os
import openai
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
import asyncio
import json
import uuid
from datetime import datetime
import pdfplumber
import PyPDF2

# Load environment variables
load_dotenv()

class OpenAIService:
    def __init__(self):
        # Initialize OpenAI client
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key or api_key == 'sk-proj-your-openai-key-here':
            print("⚠️  OPENAI_API_KEY not configured - OpenAI service will not work")
            self.client = None
        else:
            self.client = openai.OpenAI(api_key=api_key)
        
        self.model = os.getenv('OPENAI_MODEL', 'gpt-4o-mini')
        self.embedding_model = os.getenv('OPENAI_EMBEDDING_MODEL', 'text-embedding-3-small')
        self.max_tokens = int(os.getenv('OPENAI_MAX_TOKENS', '4000'))
        self.temperature = float(os.getenv('OPENAI_TEMPERATURE', '0.1'))
        
        # Vector Store configuration
        self.batch_size = int(os.getenv('VECTOR_STORE_BATCH_SIZE', '100'))
        self.chunk_size = int(os.getenv('VECTOR_STORE_CHUNK_SIZE', '1000'))
        self.chunk_overlap = int(os.getenv('VECTOR_STORE_CHUNK_OVERLAP', '200'))
        
        # In-memory vector store (en production, utiliser une vraie base vectorielle)
        self.vector_store: Dict[str, Dict[str, Any]] = {}
    
    async def extract_text_from_document(self, file_path: str, file_type: str) -> str:
        """Extrait le texte d'un document pour l'analyse."""
        try:
            # Vérifier si c'est un fichier S3
            if file_path.startswith('documents/'):
                # Télécharger depuis S3
                from app.services.s3_service import s3_service
                content = await s3_service.download_file(file_path)
                
                if file_type == 'text/plain':
                    return content.decode('utf-8')
                elif file_type == 'application/pdf':
                    # Sauvegarder temporairement et extraire avec pdfplumber
                    import tempfile
                    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_file:
                        tmp_file.write(content)
                        tmp_file.flush()
                        
                        text = ""
                        with pdfplumber.open(tmp_file.name) as pdf:
                            for page in pdf.pages:
                                page_text = page.extract_text()
                                if page_text:
                                    text += page_text + "\n"
                        
                        # Nettoyer le fichier temporaire
                        os.unlink(tmp_file.name)
                        return text.strip() if text else f"Impossible d'extraire le texte du PDF: {os.path.basename(file_path)}"
                else:
                    return f"Type de fichier non supporté pour S3: {file_type}"
            else:
                # Fichier local
                if file_type == 'text/plain':
                    with open(file_path, 'r', encoding='utf-8') as f:
                        return f.read()
                elif file_type == 'application/pdf':
                    # Extraction réelle du PDF avec pdfplumber
                    text = ""
                    with pdfplumber.open(file_path) as pdf:
                        for page in pdf.pages:
                            page_text = page.extract_text()
                            if page_text:
                                text += page_text + "\n"
                    return text.strip() if text else f"Impossible d'extraire le texte du PDF: {os.path.basename(file_path)}"
                elif 'word' in file_type or 'document' in file_type:
                    # Pour les documents Word, on pourrait utiliser python-docx
                    return f"Extraction Word non implémentée: {os.path.basename(file_path)}"
                else:
                    return f"Type de fichier non supporté: {file_type}"
                
        except Exception as e:
            raise Exception(f"Erreur lors de l'extraction du texte: {str(e)}")
    
    def chunk_text(self, text: str) -> List[str]:
        """Divise le texte en chunks pour l'embedding."""
        chunks = []
        start = 0
        
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            chunk = text[start:end]
            
            # Ajuster la fin pour éviter de couper au milieu d'un mot
            if end < len(text):
                last_space = chunk.rfind(' ')
                if last_space > start + self.chunk_size // 2:
                    end = start + last_space
                    chunk = text[start:end]
            
            chunks.append(chunk.strip())
            start = end - self.chunk_overlap if end < len(text) else end
            
        return [chunk for chunk in chunks if chunk]
    
    async def create_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Crée les embeddings pour une liste de textes."""
        try:
            if not self.client:
                raise Exception("OpenAI client not configured - please set OPENAI_API_KEY")
            
            response = await asyncio.to_thread(
                self.client.embeddings.create,
                model=self.embedding_model,
                input=texts
            )
            return [embedding.embedding for embedding in response.data]
        except Exception as e:
            raise Exception(f"Erreur lors de la création des embeddings: {str(e)}")
    
    async def process_document(self, document_id: int, file_path: str, file_type: str, 
                             folder_id: int, organization_id: int) -> Dict[str, Any]:
        """Traite un document complet : extraction, chunking, embedding."""
        try:
            # 1. Extraire le texte
            text = await self.extract_text_from_document(file_path, file_type)
            
            # 2. Diviser en chunks
            chunks = self.chunk_text(text)
            
            # 3. Créer les embeddings par batch
            all_embeddings = []
            for i in range(0, len(chunks), self.batch_size):
                batch_chunks = chunks[i:i + self.batch_size]
                batch_embeddings = await self.create_embeddings(batch_chunks)
                all_embeddings.extend(batch_embeddings)
            
            # 4. Stocker dans le vector store
            vector_store_id = f"vs_{uuid.uuid4().hex[:12]}"
            self.vector_store[vector_store_id] = {
                'document_id': document_id,
                'folder_id': folder_id,
                'organization_id': organization_id,
                'chunks': chunks,
                'embeddings': all_embeddings,
                'metadata': {
                    'file_type': file_type,
                    'processed_at': datetime.utcnow().isoformat(),
                    'chunk_count': len(chunks)
                }
            }
            
            return {
                'vector_store_id': vector_store_id,
                'chunk_count': len(chunks),
                'status': 'processed'
            }
            
        except Exception as e:
            raise Exception(f"Erreur lors du traitement du document: {str(e)}")
    
    async def search_documents(self, query: str, organization_id: int, 
                             folder_id: Optional[int] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Recherche sémantique dans les documents."""
        try:
            # 1. Créer l'embedding de la requête
            query_embedding = await self.create_embeddings([query])
            query_vector = query_embedding[0]
            
            # 2. Calculer les similarités
            results = []
            for vector_id, vector_data in self.vector_store.items():
                if vector_data['organization_id'] != organization_id:
                    continue
                    
                if folder_id and vector_data['folder_id'] != folder_id:
                    continue
                
                # Calculer la similarité cosinus
                similarities = []
                for embedding in vector_data['embeddings']:
                    similarity = self.cosine_similarity(query_vector, embedding)
                    similarities.append(similarity)
                
                # Prendre la meilleure similarité
                max_similarity = max(similarities) if similarities else 0
                best_chunk_idx = similarities.index(max_similarity) if similarities else 0
                
                results.append({
                    'vector_store_id': vector_id,
                    'document_id': vector_data['document_id'],
                    'folder_id': vector_data['folder_id'],
                    'similarity': max_similarity,
                    'chunk': vector_data['chunks'][best_chunk_idx],
                    'chunk_index': best_chunk_idx,
                    'metadata': vector_data['metadata']
                })
            
            # 3. Trier par similarité et retourner les meilleurs résultats
            results.sort(key=lambda x: x['similarity'], reverse=True)
            return results[:limit]
            
        except Exception as e:
            raise Exception(f"Erreur lors de la recherche: {str(e)}")
    
    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calcule la similarité cosinus entre deux vecteurs."""
        import math
        
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        magnitude1 = math.sqrt(sum(a * a for a in vec1))
        magnitude2 = math.sqrt(sum(a * a for a in vec2))
        
        if magnitude1 == 0 or magnitude2 == 0:
            return 0
        
        return dot_product / (magnitude1 * magnitude2)
    
    async def generate_summary(self, document_id: int, organization_id: int) -> str:
        """Génère un résumé d'un document."""
        try:
            if not self.client:
                raise Exception("OpenAI client not configured - please set OPENAI_API_KEY")
            
            # Trouver le document dans le vector store
            document_data = None
            for vector_data in self.vector_store.values():
                if (vector_data['document_id'] == document_id and 
                    vector_data['organization_id'] == organization_id):
                    document_data = vector_data
                    break
            
            if not document_data:
                raise Exception("Document non trouvé dans le vector store")
            
            # Combiner tous les chunks
            full_text = " ".join(document_data['chunks'])
            
            # Générer le résumé avec OpenAI
            prompt = f"""Tu es un assistant spécialisé dans l'analyse de documents d'investissement. 
Résume le document de manière concise et professionnelle, en mettant l'accent sur les points clés financiers et stratégiques.

Document à résumer:
{full_text}"""
            
            response = await asyncio.to_thread(
                self.client.chat.completions.create,
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            raise Exception(f"Erreur lors de la génération du résumé: {str(e)}")
    
    async def ask_question(self, question: str, document_id: int, organization_id: int) -> str:
        """Pose une question sur un document spécifique."""
        try:
            if not self.client:
                raise Exception("OpenAI client not configured - please set OPENAI_API_KEY")
            
            # Trouver le document
            document_data = None
            for vector_data in self.vector_store.values():
                if (vector_data['document_id'] == document_id and 
                    vector_data['organization_id'] == organization_id):
                    document_data = vector_data
                    break
            
            if not document_data:
                raise Exception("Document non trouvé dans le vector store")
            
            # Utiliser TOUS les chunks du document pour une meilleure compréhension
            all_chunks = document_data['chunks']
            full_context = " ".join(all_chunks)
            
            # Générer la réponse avec OpenAI
            prompt = f"""Tu es un assistant spécialisé dans l'analyse de documents d'investissement. 
Réponds aux questions en te basant uniquement sur le contenu du document fourni. 
Analyse TOUT le contenu du document pour donner une réponse complète et précise.
Si tu ne trouves pas la réponse dans le document, dis-le clairement.

CONTENU COMPLET DU DOCUMENT:
{full_context}

Question: {question}

Instructions:
- Réponds de manière détaillée et professionnelle
- Cite des chiffres et données spécifiques du document
- Si la question porte sur un calcul, fais-le
- Structure ta réponse de manière claire"""
            
            response = await asyncio.to_thread(
                self.client.chat.completions.create,
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )
            
            return response.choices[0].message.content
                
        except Exception as e:
            raise Exception(f"Erreur lors de la génération de la réponse: {str(e)}")
    
    async def analyze_folder(self, folder_id: int, organization_id: int, analysis_type: str = "comprehensive", context: str = "", db=None) -> Dict[str, Any]:
        """Analyse complète d'un dossier d'investissement."""
        try:
            # Récupérer tous les documents du dossier depuis la base de données
            if db is None:
                from app.core.database import get_db
                from app.models.document import Document
                db = next(get_db())
            
            from app.models.document import Document
            from app.models.folder import Folder
            from app.models.fund import Fund
            
            # Récupérer les documents du dossier avec vérification de l'organisation
            documents = db.query(Document).join(Folder).join(Fund).filter(
                Document.folder_id == folder_id,
                Document.status.in_(['processed', 'processing']),
                Fund.organization_id == organization_id
            ).all()
            
            print(f"Documents trouvés: {len(documents)}")
            if not documents:
                raise Exception("Aucun document trouvé dans ce dossier")
            
            # Traiter chaque document pour l'analyse
            folder_documents = []
            for doc in documents:
                try:
                    print(f"Traitement du document {doc.id}: {doc.name} ({doc.file_type})")
                    # Extraire le texte du document
                    text = await self.extract_text_from_document(doc.file_path, doc.file_type)
                    print(f"Texte extrait: {len(text)} caractères")
                    chunks = self.chunk_text(text)
                    print(f"Chunks créés: {len(chunks)}")
                    
                    folder_documents.append({
                        'document_id': doc.id,
                        'folder_id': folder_id,
                        'organization_id': organization_id,
                        'chunks': chunks,
                        'document_name': doc.name,
                        'file_type': doc.file_type
                    })
                except Exception as e:
                    print(f"Erreur lors du traitement du document {doc.id}: {e}")
                    import traceback
                    traceback.print_exc()
                    continue
            
            # Combiner tout le contenu des documents
            all_content = []
            document_names = []
            for doc in folder_documents:
                all_content.extend(doc['chunks'])
                document_names.append(f"Document: {doc.get('document_name', 'Inconnu')}")
            
            full_context = "\n\n".join(all_content)
            documents_summary = "\n".join(document_names)
            
            # Générer l'analyse selon le type demandé
            if analysis_type == "comprehensive":
                context_section = f"\n\nCONTEXTE FOURNI PAR L'UTILISATEUR:\n{context}\n" if context else ""
                prompt = f"""Tu es un expert en analyse d'investissement en capital-risque. 
Analyse ce dossier d'investissement de manière complète et professionnelle.

DOCUMENTS ANALYSÉS:
{documents_summary}

CONTENU COMPLET DU DOSSIER:
{full_context}{context_section}

Fournis une analyse structurée incluant:

1. **RÉSUMÉ EXÉCUTIF**
   - Synthèse de l'opportunité d'investissement
   - Points clés à retenir

2. **ANALYSE FINANCIÈRE**
   - Valorisation de l'entreprise (plusieurs méthodes si possible)
   - Métriques financières clés
   - Projections et hypothèses

3. **ANALYSE MARCHÉ**
   - Taille du marché (TAM, SAM, SOM)
   - Position concurrentielle
   - Avantages compétitifs

4. **ANALYSE ÉQUIPE**
   - Profil et expérience de l'équipe
   - Points forts et faiblesses

5. **RECOMMANDATIONS**
   - Montant d'investissement suggéré
   - Structure de l'investissement
   - Conditions et clauses importantes
   - To-do list pour l'analyse approfondie

6. **RISQUES IDENTIFIÉS**
   - Risques principaux
   - Mitigation proposée

7. **AVIS GLOBAL**
   - Score d'attractivité (1-10)
   - Justification du score
   - Recommandation finale

Sois précis, cite des chiffres du dossier, et propose des analyses concrètes."""
            
            elif analysis_type == "valuation":
                context_section = f"\n\nCONTEXTE FOURNI PAR L'UTILISATEUR:\n{context}\n" if context else ""
                prompt = f"""Tu es un expert en valorisation d'entreprises. 
Calcule la valorisation de cette entreprise en utilisant plusieurs méthodes.

CONTENU DU DOSSIER:
{full_context}{context_section}

Fournis:
1. **MÉTHODES DE VALORISATION APPLIQUÉES**
2. **CALCULS DÉTAILLÉS** pour chaque méthode
3. **VALORISATION FINALE** avec justification
4. **SENSIBILITÉ** aux hypothèses clés
5. **COMPARAISONS** avec des entreprises similaires"""
            
            elif analysis_type == "todo":
                context_section = f"\n\nCONTEXTE FOURNI PAR L'UTILISATEUR:\n{context}\n" if context else ""
                prompt = f"""Tu es un analyste d'investissement expérimenté.
Crée une liste de tâches détaillée pour analyser ce dossier.

CONTENU DU DOSSIER:
{full_context}{context_section}

Fournis une to-do list structurée par catégories:
1. **VÉRIFICATIONS FINANCIÈRES**
2. **ANALYSE MARCHÉ**
3. **DUE DILIGENCE ÉQUIPE**
4. **VÉRIFICATIONS TECHNIQUES**
5. **ANALYSE JURIDIQUE**
6. **RENCONTRES À ORGANISER**
7. **DOCUMENTS À DEMANDER**

Chaque tâche doit être spécifique et actionnable."""
            
            # Générer l'analyse avec OpenAI
            if not self.client:
                raise Exception("OpenAI client not configured - please set OPENAI_API_KEY")
            
            response = await asyncio.to_thread(
                self.client.chat.completions.create,
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=6000,
                temperature=self.temperature
            )
            
            analysis = response.choices[0].message.content
            
            return {
                "analysis_type": analysis_type,
                "folder_id": folder_id,
                "documents_analyzed": len(folder_documents),
                "analysis": analysis,
                "generated_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            raise Exception(f"Erreur lors de l'analyse du dossier: {str(e)}")

# Instance globale
openai_service = OpenAIService()