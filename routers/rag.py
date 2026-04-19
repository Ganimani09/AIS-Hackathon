from fastapi import APIRouter, Request
import logging
import os
try:
    from langchain_chroma import Chroma
except ImportError:
    Chroma = None

from langchain_core.documents import Document
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
try:
    from langchain.chains import create_retrieval_chain
    from langchain.chains.combine_documents import create_stuff_documents_chain
except ImportError:
    create_retrieval_chain = None
    create_stuff_documents_chain = None


try:
    from langchain_community.embeddings.sentence_transformer import SentenceTransformerEmbeddings
    embedding_function = SentenceTransformerEmbeddings(model_name="all-MiniLM-L6-v2")
except:
    embedding_function = None

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/rag", tags=["RAG"])

vectorstore = None
llm = None

try:
    LLM_API_KEY = os.getenv("GROQ_API_KEY")
    if LLM_API_KEY and embedding_function:
        # Using Llama 3 on Groq for RAG reasoning
        llm = ChatGroq(model_name="llama-3.3-70b-versatile", groq_api_key=LLM_API_KEY)
        vectorstore = Chroma(persist_directory="./chroma_db", embedding_function=embedding_function, collection_name="school_orders_langchain")
        
        # Seed logic
        if len(vectorstore.get()["ids"]) == 0:
            docs = [
                Document(page_content="Приказ №76 МОН РК: При отсутствии учителя допускается замена учителем того же профиля. Максимальная нагрузка при замене не должна превышать 36 часов в неделю.", metadata={"source": "Приказ 76"}),
                Document(page_content="Приказ №110: Запрещается оставлять классы без присмотра. Директор обязан согласовать замену в течение 2 часов.", metadata={"source": "Приказ 110"}),
                Document(page_content="Приказ №130: В случае болезни преподавателя, необходимо предоставить медицинскую справку не позднее 3 дней.", metadata={"source": "Приказ 130"})
            ]
            vectorstore.add_documents(docs)
            logger.info("LangChain ChromaDB vectorstore seeded.")
except Exception as e:
    logger.error(f"LangChain RAG init failed: {e}")

import json
from langchain_core.messages import HumanMessage, SystemMessage

@router.post("/ask")
async def ask_rag(request: Request):
    data = await request.json()
    question = data.get("question", "")
    answers = data.get("answers", None) # For second step
    
    if not (vectorstore and llm):
        return {"success": True, "answer": "Стандартный ответ: Согласно Приказу №76, замена разрешена.", "source": "offline"}

    try:
        # 1. Intent Detection: Is this a request to CREATE a document?
        intent_prompt = f"""Анализируй запрос директора: "{question}"
        Это запрос на СОЗДАНИЕ или ГЕНЕРАЦИЮ официального документа (приказа, распоряжения)?
        Ответь только JSON: {{"is_document_request": true/false, "doc_type": "приказ о замене|...|null"}}"""
        
        intent_res = await asyncio.to_thread(llm.invoke, [HumanMessage(content=intent_prompt)])
        intent_data = json.loads(intent_res.content.replace("```json", "").replace("```", "").strip())
        
        if intent_data.get("is_document_request") and not answers:
            # 2. Secretarial Flow: Generate clarifying questions
            questions_prompt = f"""Директор хочет создать {intent_data['doc_type']}. 
            Запрос: "{question}"
            Сгенерируй ровно 3 коротких уточняющих вопроса, необходимых для заполнения шаблона.
            Верни ТОЛЬКО список строк в JSON: {{"questions": ["...", "...", "..."]}}"""
            
            q_res = await asyncio.to_thread(llm.invoke, [HumanMessage(content=questions_prompt)])
            q_data = json.loads(q_res.content.replace("```json", "").replace("```", "").strip())
            
            return {
                "success": True, 
                "needs_clarification": True, 
                "questions": q_data.get("questions", []),
                "doc_type": intent_data.get("doc_type"),
                "answer": "Для подготовки документа мне нужно несколько уточнений:"
            }

        # 3. Finalize Document or standard RAG
        retriever = vectorstore.as_retriever(search_kwargs={"k": 2})
        docs = await asyncio.to_thread(retriever.get_relevant_documents, question)
        context = "\n".join([d.page_content for d in docs])

        if answers:
            # Generate the final official document
            final_prompt = f"""Контекст приказов: {context}
            Директор хочет создать {intent_data.get('doc_type', 'документ')}.
            Исходный запрос: {question}
            Уточнения от директора: {json.dumps(answers, ensure_ascii=False)}
            
            Составь текст ОФИЦИАЛЬНОГО ПРИКАЗА в строгом бюрократическом стиле РК. 
            Используй ссылки на законодательство из контекста."""
            
            res = await asyncio.to_thread(llm.invoke, [HumanMessage(content=final_prompt)])
            return {"success": True, "answer": res.content, "source": "AI Secretary Model"}

        # Standard RAG Flow
        prompt = ChatPromptTemplate.from_template(
            "Answer based strictly on context.\nContext: {context}\nQuestion: {input}"
        )
        document_chain = create_stuff_documents_chain(llm, prompt)
        retrieval_chain = create_retrieval_chain(retriever, document_chain)
        
        import asyncio
        response = await asyncio.to_thread(retrieval_chain.invoke, {"input": question})
        return {"success": True, "answer": response["answer"], "source": "Chroma DB / Llama 3"}

    except Exception as e:
        logger.error(f"RAG Error: {e}")
        return {"success": False, "error": str(e)}

import asyncio
