import os
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from tools import web_search , scrape_url 
from dotenv import load_dotenv

load_dotenv()

#model setup 
llm = ChatOpenAI(
    max_tokens = 900,  # Groq free tier caps qwen at 1000 output tokens per minute; keep each reply under it
    model = "qwen/qwen3.8-27b",
    temperature = 0,
    base_url = "https://api.groq.com/openai/v1",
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
    ("system", "You are an expert research writer who explains things in simple, everyday English. "
               "Write so a busy reader with no special background can understand everything on the first read."),
    ("human", """Write a detailed research report on the topic below, using only the research gathered.

Topic: {topic}

Research Gathered:
{research}

Writing style:
- Use simple to medium English: short sentences, common words, active voice.
- When you must use a technical term, explain it in plain words the first time.
- Use concrete details from the research: names, numbers, dates, places and examples.
- Do not invent facts. If the research does not cover something, say so briefly.
- Keep the whole report under 600 words so it is never cut off.

Structure the report with these markdown headings:
## Summary
3 to 4 sentences that give the main points in plain language.
## Background
What the topic is and why people care about it.
## Key Findings
5 findings. Give each one a short bold title, then 2 to 3 sentences explaining it with details from the research.
## What This Means
Who is affected, what could happen next, and any open questions or risks.
## Conclusion
A short wrap-up in 2 to 3 sentences.
## Sources
A bullet list of every URL found in the research."""),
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

