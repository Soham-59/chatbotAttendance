

# import warnings
# warnings.filterwarnings("ignore", category=DeprecationWarning)
# warnings.filterwarnings("ignore", category=UserWarning)

# import streamlit as st
# import os
# import re
# from typing import List, Dict, Tuple

# from langchain_google_genai import ChatGoogleGenerativeAI
# from langchain.chains import ConversationalRetrievalChain
# from langchain_community.vectorstores.faiss import FAISS
# from langchain.memory import ConversationBufferMemory
# from langchain_community.embeddings import HuggingFaceEmbeddings

# API_KEY = "AIzaSyCBEjt6AP55QnzqWP814m-T-gH1qF1taZQ"
# LLM_MODEL = "gemini-2.0-flash"

# # ----------------------------------------------------
# # LOAD VECTOR DB
# # ----------------------------------------------------
# @st.cache_resource
# def load_rag():
#     try:
#         embeddings = HuggingFaceEmbeddings(
#             model_name="sentence-transformers/all-MiniLM-L6-v2"
#         )

#         vector_store = FAISS.load_local(
#             "chatbot_vector_db",
#             embeddings,
#             allow_dangerous_deserialization=True
#         )

#         # Initialize Gemini
#         llm = ChatGoogleGenerativeAI(
#             model=LLM_MODEL,
#             google_api_key=API_KEY,
#             temperature=0.1,
#             convert_system_message_to_human=True
#         )

#         memory = ConversationBufferMemory(
#             memory_key="chat_history",
#             return_messages=True
#         )

#         convo_chain = ConversationalRetrievalChain.from_llm(
#             llm=llm,
#             retriever=vector_store.as_retriever(search_kwargs={"k": 50}),
#             memory=memory,
#             verbose=False,
#         )

#         return convo_chain, vector_store, True

#     except Exception as e:
#         st.error(f"Error loading RAG: {e}")
#         return None, None, False


# # ----------------------------------------------------
# # PARSE VECTOR DB RECORDS
# # ----------------------------------------------------
# def parse_records_from_docs(docs: List) -> List[Dict]:
#     records = []

#     pattern = re.compile(
#         r"subject:\s*([^|]+)\|\s*"
#         r"date:\s*([^|]+)\|\s*"
#         r"roll_no:\s*([^|]+)\|\s*"
#         r"name:\s*([^|]+)\|\s*"
#         r"status:\s*([^\n|]+)",
#         re.IGNORECASE
#     )

#     for doc in docs:
#         text = doc.page_content if hasattr(doc, "page_content") else str(doc)
#         matches = pattern.findall(text)

#         for m in matches:
#             subject, date, roll, name, status = [x.strip() for x in m]
#             records.append({
#                 "subject": subject.lower(),
#                 "date": date,
#                 "name": name,
#                 "roll_no": roll,
#                 "status": status.lower(),
#             })

#     return records


# def normalize_status(s: str):
#     s = s.strip().lower()
#     if s in ["1", "present", "p", "yes", "true"]:
#         return "present"
#     if s in ["0", "absent", "a", "no", "false"]:
#         return "absent"
#     return s


# # ----------------------------------------------------
# # CUSTOM LOGIC — CHECK PRESENCE
# # ----------------------------------------------------
# def find_student_presence(vector_store, subject, date, student):
#     subject = subject.strip().lower()
#     student = student.strip().lower()

#     docs = vector_store.as_retriever(search_kwargs={"k": 50}).get_relevant_documents(
#         f"subject: {subject} | date: {date}"
#     )

#     records = parse_records_from_docs(docs)

#     for r in records:
#         if r["subject"] == subject and r["date"] == date:
#             if r["name"].lower() == student or student in r["name"].lower():
#                 r["status"] = normalize_status(r["status"])
#                 return True, r

#     return False, {}


# # ----------------------------------------------------
# # CUSTOM LOGIC — LIST PRESENT STUDENTS
# # ----------------------------------------------------
# def list_present_students(vector_store, subject, date):
#     subject = subject.strip().lower()

#     docs = vector_store.as_retriever(search_kwargs={"k": 50}).get_relevant_documents(
#         f"subject: {subject} | date: {date}"
#     )

#     records = parse_records_from_docs(docs)
#     present = []

#     for r in records:
#         if r["subject"] == subject and r["date"] == date:
#             r["status"] = normalize_status(r["status"])
#             if r["status"] == "present":
#                 present.append(r)

#     return present


# # ----------------------------------------------------
# # STREAMLIT UI
# # ----------------------------------------------------
# def main():
#     st.set_page_config(page_title="Attendance Chatbot", layout="wide")
#     st.title("📚 Attendance AI Chatbot")

#     if "conversation" not in st.session_state:
#         convo, vstore, ok = load_rag()
#         st.session_state.conversation = convo
#         st.session_state.vstore = vstore
#         st.session_state.loaded = ok
#         st.session_state.history = []

#     if not st.session_state.loaded:
#         st.error("Vector DB missing!")
#         return

#     # Show chat history
#     for msg in st.session_state.history:
#         with st.chat_message(msg["role"]):
#             st.markdown(msg["text"])

#     # Input box
#     if prompt := st.chat_input("Ask about attendance..."):
#         st.session_state.history.append({"role": "user", "text": prompt})
#         with st.chat_message("user"):
#             st.write(prompt)

#         # MATCH CUSTOM QUERY FIRST
#         m1 = re.search(
#             r"is\s+(.+)\s+present\s+in\s+(.+)\s+on\s+(\d{4}-\d{2}-\d{2})",
#             prompt,
#             re.I,
#         )

#         if m1:
#             student, subject, date = m1.groups()
#             found, rec = find_student_presence(
#                 st.session_state.vstore, subject, date, student
#             )
#             if found:
#                 answer = f"✔ {rec['name']} was **{rec['status']}** in **{subject}** on **{date}**."
#             else:
#                 answer = f"❌ No record found for {student} on {date} in {subject}."

#             with st.chat_message("assistant"):
#                 st.markdown(answer)
#             st.session_state.history.append({"role": "assistant", "text": answer})
#             return

#         # PRESENT STUDENTS LIST
#         m2 = re.search(
#             r"present students for\s+(.+)\s+on\s+(\d{4}-\d{2}-\d{2})",
#             prompt,
#             re.I,
#         )

#         if m2:
#             subject, date = m2.groups()
#             students = list_present_students(
#                 st.session_state.vstore, subject, date
#             )
#             if students:
#                 names = ", ".join(s["name"].title() for s in students)
#                 answer = f"✔ Present students in **{subject}** on **{date}**:\n\n{names}"
#             else:
#                 answer = f"❌ No present records for {subject} on {date}"

#             with st.chat_message("assistant"):
#                 st.markdown(answer)
#             st.session_state.history.append({"role": "assistant", "text": answer})
#             return

#         # OTHERWISE → DEFAULT RAG
#         with st.chat_message("assistant"):
#             response = st.session_state.conversation({"question": prompt})
#             answer = response["answer"]
#             st.write(answer)

#         st.session_state.history.append({"role": "assistant", "text": answer})


# if __name__ == "__main__":
#     main()


# chatbot.py (FINAL CLEAN VERSION) *********** imp code ***************8
# import warnings
# warnings.filterwarnings("ignore", category=DeprecationWarning)
# warnings.filterwarnings("ignore", category=UserWarning)

# import os
# import re
# import streamlit as st
# from typing import List, Dict, Tuple

# from langchain_google_genai import ChatGoogleGenerativeAI
# from langchain.chains import ConversationalRetrievalChain
# from langchain_community.vectorstores.faiss import FAISS
# from langchain.memory import ConversationBufferMemory
# from langchain_community.embeddings import HuggingFaceEmbeddings


# API_KEY = "YOUR_API_KEY"
# LLM_MODEL = "gemini-2.0-flash"

# VECTOR_DB = "chatbot_vector_db"


# # ---------------- NORMALIZERS ----------------

# def norm(x: str) -> str:
#     if not x:
#         return ""
#     return x.strip().lower().replace("_", " ").replace("-", " ").replace("  ", " ")


# def normalize_status(x: str) -> str:
#     x = x.strip().lower()
#     if x in ("1", "present", "p", "yes", "true"):
#         return "present"
#     if x in ("0", "absent", "a", "no", "false"):
#         return "absent"
#     return x


# # ---------------- PARSER ----------------

# def parse_records(docs: List) -> List[Dict]:
#     """Extract structured attendance rows from FAISS docs."""
#     recs = []

#     pattern = re.compile(
#         r"subject:\s*([^|]+)\|\s*date:\s*([^|]+)\|\s*roll_no:\s*([^|]+)\|\s*name:\s*([^|]+)\|\s*status:\s*([^\n|]+)",
#         re.I
#     )

#     for d in docs:
#         text = getattr(d, "page_content", str(d))

#         for m in pattern.findall(text):
#             subject, date, roll, name, status = [v.strip() for v in m]

#             recs.append({
#                 "subject": norm(subject),
#                 "date": date.strip()[:10],     # ensure yyyy-mm-dd only
#                 "roll": roll.strip(),
#                 "name": name.strip(),
#                 "status": normalize_status(status)
#             })

#     return recs


# # ---------------- SEARCH HELPERS ----------------

# def get_docs(store, q):
#     try:
#         return store.as_retriever(search_kwargs={"k": 50}).get_relevant_documents(q)
#     except:
#         return store.similarity_search(q, k=50)


# def find_student(store, subject, date, student):

#     subject = norm(subject)
#     student = norm(student)
#     date = date.strip()[:10]

#     queries = [
#         f"{student} {subject} {date}",
#         f"subject: {subject}",
#         f"date: {date}",
#         student
#     ]

#     for q in queries:
#         docs = get_docs(store, q)
#         recs = parse_records(docs)

#         for r in recs:
#             if r["subject"] == subject and r["date"] == date:
#                 if norm(r["name"]) == student:
#                     return True, r

#     return False, {}


# def list_present(store, subject, date):

#     subject = norm(subject)
#     date = date.strip()[:10]

#     docs = get_docs(store, f"{subject} {date}")
#     recs = parse_records(docs)

#     pres = []
#     seen = set()
#     for r in recs:
#         if r["status"] == "present" and r["subject"] == subject and r["date"] == date:
#             key = norm(r["name"])
#             if key not in seen:
#                 seen.add(key)
#                 pres.append(r)

#     return pres


# def list_absent(store, subject, date):

#     subject = norm(subject)
#     date = date.strip()[:10]

#     docs = get_docs(store, f"{subject} {date}")
#     recs = parse_records(docs)

#     absn = []
#     seen = set()
#     for r in recs:
#         if r["status"] == "absent" and r["subject"] == subject and r["date"] == date:
#             key = norm(r["name"])
#             if key not in seen:
#                 seen.add(key)
#                 absn.append(r)

#     return absn


# # ---------------- STREAMLIT ----------------

# @st.cache_resource
# def load_rag():
#     emb = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

#     store = FAISS.load_local(
#         VECTOR_DB,
#         emb,
#         allow_dangerous_deserialization=True
#     )

#     llm = ChatGoogleGenerativeAI(
#         model=LLM_MODEL,
#         google_api_key=API_KEY,
#         temperature=0.1,
#         convert_system_message_to_human=True
#     )

#     mem = ConversationBufferMemory(return_messages=True)

#     chain = ConversationalRetrievalChain.from_llm(
#         llm=llm,
#         retriever=store.as_retriever(search_kwargs={"k": 20}),
#         memory=mem
#     )

#     return chain, store


# def main():

#     st.title("📘 Attendance AI Chatbot")

#     chain, store = load_rag()

#     if "history" not in st.session_state:
#         st.session_state.history = []

#     for h in st.session_state.history:
#         with st.chat_message(h["role"]):
#             st.markdown(h["msg"])

#     prompt = st.chat_input("Ask about attendance...")

#     if not prompt:
#         return

#     st.session_state.history.append({"role": "user", "msg": prompt})

#     # ----- Structured Queries -----

#     # 1. specific student
#     m1 = re.search(r"is\s+(.+?)\s+present\s+in\s+(.+?)\s+on\s+(\d{4}-\d{2}-\d{2})", prompt, re.I)

#     # 2. list present
#     m2 = re.search(r"present\s+students\s+in\s+(.+?)\s+on\s+(\d{4}-\d{2}-\d{2})", prompt, re.I)

#     # 3. list absent
#     m3 = re.search(r"absent\s+students\s+in\s+(.+?)\s+on\s+(\d{4}-\d{2}-\d{2})", prompt, re.I)

#     # ---- HANDLING ----

#     if m1:
#         name, subject, date = m1.groups()
#         ok, rec = find_student(store, subject, date, name)
#         if ok:
#             ans = f"✔ **{rec['name']}** was **{rec['status']}** in **{subject}** on **{date}**."
#         else:
#             ans = f"❌ No record found for **{name}** on **{date}** in **{subject}**."

#     elif m2:
#         subject, date = m2.groups()
#         pres = list_present(store, subject, date)
#         if pres:
#             ans = "✔ Present students:\n" + "\n".join(f"- {r['name']}" for r in pres)
#         else:
#             ans = "❌ No present students found."

#     elif m3:
#         subject, date = m3.groups()
#         absn = list_absent(store, subject, date)
#         if absn:
#             ans = "❌ Absent students:\n" + "\n".join(f"- {r['name']}" for r in absn)
#         else:
#             ans = "✔ No absent students."

#     else:
#         response = chain({"question": prompt})
#         ans = response.get("answer", str(response))

#     st.session_state.history.append({"role": "assistant", "msg": ans})

#     with st.chat_message("assistant"):
#         st.markdown(ans)


# if __name__ == "__main__":
#     main()





import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=UserWarning)

import os
import re
import streamlit as st
import pandas as pd
from typing import List, Dict, Tuple

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.chains import ConversationalRetrievalChain
from langchain_community.vectorstores.faiss import FAISS
from langchain.memory import ConversationBufferMemory
from langchain_community.embeddings import HuggingFaceEmbeddings


def smart_extract_intent(text, subjects, student_names):
    t = text.lower()

    # ---------- Find date ----------
    date = None
    # yyyy-mm-dd
    m = re.search(r"\d{4}-\d{2}-\d{2}", t)
    if m:
        date = m.group(0)
    else:
        # natural date "24 nov" or "24 november"
        m2 = re.search(r"(\d{1,2})\s*(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", t)
        if m2:
            day = m2.group(1).zfill(2)
            month_map = {
                "jan":"01","feb":"02","mar":"03","apr":"04","may":"05","jun":"06",
                "jul":"07","aug":"08","sep":"09","oct":"10","nov":"11","dec":"12"
            }
            month = month_map[m2.group(2)]
            year = "2025"   # FIXED YEAR (your data)
            date = f"{year}-{month}-{day}"

    # ---------- Find subject ----------
    subject = None
    for s in subjects:
        if s.lower() in t:
            subject = s
    # fuzzy short code
    subj_map = {
        "ai": "Artificial Intelligence",
        "dl": "Dl",
        "cao": "Cao",
        "dm": "Dm",
        "machine learning": "Machine Learning"
    }
    for key,val in subj_map.items():
        if key in t:
            subject = val

    # ---------- Find student ----------
    student = None
    for s in student_names:
        if s.lower() in t:
            student = s

    # ---------- Detect intent ----------
    if "present" in t and student and subject and date:
        return "check_presence", student, subject, date

    if ("present" in t or "who present" in t or "list present" in t) and subject and date:
        return "list_present", None, subject, date

    if ("absent" in t or "who absent" in t) and subject and date:
        return "list_absent", None, subject, date

    return None, None, None, None



# ========== CONFIG ==========
API_KEY = "AIzaSyCBEjt6AP55QnzqWP814m-T-gH1qF1taZQ"
LLM_MODEL = "gemini-2.0-flash"

VECTOR_DB_FOLDER = "chatbot_vector_db"
STUDENT_DETAILS_FOLDER = "StudentDetails"

# ========== HELPERS ==========

def norm(text: str):
    return text.strip().lower()

def normalize_status(s: str) -> str:
    s = str(s).strip().lower()
    if s in ("1", "present", "p", "yes", "true"):
        return "present"
    if s in ("0", "absent", "a", "no", "false"):
        return "absent"
    return s

# ------------- PARSE RECORDS FROM FAISS --------------

def parse_records(docs: List) -> List[Dict]:
    records = []

    pattern = re.compile(
        r"subject\s*:\s*([^|]+)\|\s*date\s*:\s*([^|]+)\|\s*roll_no\s*:\s*([^|]+)\|\s*name\s*:\s*([^|]+)\|\s*status\s*:\s*([^\n|]+)",
        re.IGNORECASE
    )

    for d in docs:
        text = d.page_content
        for sub, dat, roll, name, stat in pattern.findall(text):
            records.append({
                "subject": norm(sub),
                "date": dat.strip()[:10],
                "roll_no": roll.strip(),
                "name": name.strip(),
                "status": normalize_status(stat),
            })
    return records

# ------------- LOAD STUDENT MASTER -------------

def load_student_master():
    path = os.path.join(STUDENT_DETAILS_FOLDER, "studentdetails.csv")
    if not os.path.exists(path):
        return None
    df = pd.read_csv(path)
    df["Name"] = df["Name"].astype(str).str.strip()
    return df

# ------------- RETRIEVAL HELP -------------

def get_docs(store, query, k=100):
    try:
        return store.as_retriever(search_kwargs={"k": k}).get_relevant_documents(query)
    except:
        return store.similarity_search(query, k=k)

# ------------- PRESENT / ABSENT LOGIC -------------

def get_present_students(store, subject, date):
    subject_n = norm(subject)
    date = date.strip()[:10]

    docs = get_docs(store, f"{subject_n} {date}", k=200)
    recs = parse_records(docs)

    present = []

    for r in recs:
        if r["subject"] == subject_n and r["date"] == date and r["status"] == "present":
            present.append(r["name"])

    return list(set(present))


def get_absent_students(store, subject, date):
    master = load_student_master()
    if master is None:
        return None, "No StudentDetails CSV found for this subject."

    present = set(get_present_students(store, subject, date))

    absent = []
    for name in master["Name"].tolist():
        if name not in present:
            absent.append(name)

    return absent, None

# =======================================================
# ================ LOAD RAG SYSTEM =======================
# =======================================================

@st.cache_resource
def load_bot():
    try:
        embed = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

        store = FAISS.load_local(
            VECTOR_DB_FOLDER,
            embed,
            allow_dangerous_deserialization=True
        )

        llm = ChatGoogleGenerativeAI(
            model=LLM_MODEL,
            google_api_key=API_KEY,
            temperature=0.1,
            convert_system_message_to_human=True
        )

        memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True
        )

        convo = ConversationalRetrievalChain.from_llm(
            llm=llm,
            retriever=store.as_retriever(search_kwargs={"k": 50}),
            memory=memory
        )

        return convo, store, True

    except Exception as e:
        st.error(f"Error loading RAG: {e}")
        return None, None, False

# =======================================================
# ====================== UI =============================
# =======================================================

def main():
    # --- Add session control ---
    st.sidebar.subheader("💬 Chat Session Controls")

    st.set_page_config(page_title="Attendance RAG Chatbot", layout="wide")
    st.title("📚 Attendance RAG Chatbot (Present / Absent Checker)")

    if "convo" not in st.session_state:
        convo, store, ok = load_bot()
        st.session_state.convo = convo
        st.session_state.store = store
        st.session_state.ok = ok
        st.session_state.history = []
    # --- NEW SESSION BUTTON ---
        st.sidebar.subheader("💬 Chat Session Controls")

        if st.sidebar.button("🆕 Start New Session"):
            st.session_state.history = []
            convo, store, ok = load_bot()
            st.session_state.convo = convo
            st.session_state.store = store
            st.session_state.ok = ok
            st.rerun()


    if not st.session_state.ok:
        st.error("Vector DB not found or error loading.")
        return

    # display chat history
    for m in st.session_state.history:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    if prompt := st.chat_input("Ask attendance queries…"):

        st.session_state.history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        store = st.session_state.store
        answer = None

        # ------------------ LOAD SUBJECTS + STUDENTS -------------------
        subjects = [d for d in os.listdir("Attendance") if os.path.isdir(f"Attendance/{d}")]

        student_df = load_student_master()
        student_names = student_df["Name"].tolist() if student_df is not None else []

        # ------------------ INTELLIGENT NATURAL LANGUAGE PARSER ------------------
        intent, student, subject, date = smart_extract_intent(prompt, subjects, student_names)


        # ----  CUSTOM RESULT SENDER ----
        def show_answer(a):
            st.session_state.history.append({"role": "assistant", "content": a})
            with st.chat_message("assistant"):
                st.markdown(a)

        # ------------------ SMART INTENT PROCESSING ------------------

        # 1️⃣ Check specific student's presence
        if intent == "check_presence" and student and subject and date:
            present_list = get_present_students(store, subject, date)
            if student in present_list:
                answer = f"✔ **{student}** was **present** in **{subject}** on **{date}**."
            else:
                answer = f"❌ **{student}** was **absent / not found** in **{subject}** on **{date}**."
            show_answer(answer)
            return

        # 2️⃣ Present list
        if intent == "list_present" and subject and date:
            pres = get_present_students(store, subject, date)
            if pres:
                answer = "✔ Present students:\n" + "\n".join(f"- {p}" for p in pres)
            else:
                answer = "❌ No present students found."
            show_answer(answer)
            return

        # 3️⃣ Absent list
        if intent == "list_absent" and subject and date:
            absn, err = get_absent_students(store, subject, date)
            if err:
                answer = f"❌ {err}"
            elif absn:
                answer = "❌ Absent students:\n" + "\n".join(f"- {a}" for a in absn)
            else:
                answer = "✔ No absent students!"
            show_answer(answer)
            return

        # ------------------ FALLBACK TO YOUR OLD REGEX PATTERNS ------------------

        # 1. Is X present in Y on DATE?
        m1 = re.search(r"is\s+(.+?)\s+present\s+in\s+(.+?)\s+on\s+(\d{4}-\d{2}-\d{2})", prompt, re.I)

        # 2. present students in subject
        m2 = re.search(r"present\s+students\s+in\s+(.+?)\s+on\s+(\d{4}-\d{2}-\d{2})", prompt, re.I)

        # 3. absent students
        m3 = re.search(r"absent\s+students\s+in\s+(.+?)\s+on\s+(\d{4}-\d{2}-\d{2})", prompt, re.I)

        try:
            # ===== Strict Pattern 1 =====
            if m1:
                name, subject, date = m1.groups()
                pres = get_present_students(store, subject, date)
                if name.strip() in pres:
                    answer = f"✔ **{name}** was **present** in **{subject}** on **{date}**."
                else:
                    answer = f"❌ **{name}** was **absent / not recorded** in **{subject}** on **{date}**."
                show_answer(answer)
                return

            # ===== Strict Pattern 2 =====
            elif m2:
                subject, date = m2.groups()
                pres = get_present_students(store, subject, date)
                if pres:
                    answer = "✔ Present students:\n" + "\n".join(f"- {p}" for p in pres)
                else:
                    answer = "❌ No students marked present."
                show_answer(answer)
                return

            # ===== Strict Pattern 3 =====
            elif m3:
                subject, date = m3.groups()
                absn, err = get_absent_students(store, subject, date)
                if err:
                    answer = f"❌ {err}"
                elif absn:
                    answer = "❌ Absent students:\n" + "\n".join(f"- {a}" for a in absn)
                else:
                    answer = "✔ No absent students."
                show_answer(answer)
                return

            # -------------- FINAL FALLBACK (RAG) --------------
            result = st.session_state.convo({"question": prompt})
            answer = result.get("answer") or str(result)
            show_answer(answer)

        except Exception as e:
            answer = f"Error: {e}"
            show_answer(answer)



if __name__ == "__main__": 
    main()