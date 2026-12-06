import os
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from tools import web_search , scrape_url
from dotenv import load_dotenv
from research import GROQ_BASE_URL, MAX_TOKENS, MODEL, WRITER_HUMAN, WRITER_SYSTEM

load_dotenv()

#model setup (same model and limits as the website, see research.py)
llm = ChatOpenAI(
    max_tokens = MAX_TOKENS,
    model = MODEL,
    temperature = 0,
    base_url = GROQ_BASE_URL,
    api_key = os.getenv("GROQ_API_KEY"),
    max_retries = 8,  # shortcut: Groq free tier 429s on tokens-per-minute; retries wait out the window, upgrade the Groq plan to remove
)


#1st agent 
def build_search_agent():
    return create_agent(
        model = llm,
        tools= [web_search]
    )

#2nd agent 

def build_reader_agent():
    return create_agent(
        model = llm,
        tools = [scrape_url]
    )


#writer chain 

writer_prompt = ChatPromptTemplate.from_messages([
    ("system", WRITER_SYSTEM),
    ("human", WRITER_HUMAN),
])

writer_chain = writer_prompt | llm | StrOutputParser()

#critic_chain 

critic_prompt = ChatPromptTemplate.from_messages([
     ("system", "You are a sharp and constructive research critic. Be honest and specific."),
    ("human", """Review the research report below and evaluate it strictly.

Report:
{report}

Respond in this exact format:

Score: X/10

Strengths:
- ...
- ...

Areas to Improve:
- ...
- ...

One line verdict:
..."""),
])

critic_chain = critic_prompt | llm | StrOutputParser()

