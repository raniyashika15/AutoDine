from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated, Literal, Optional
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_core.prompts import load_prompt
from langchain_groq import ChatGroq
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import InMemorySaver
from typing_extensions import NotRequired
import re
import os
import ast
from datetime import datetime
from dotenv import load_dotenv

# Import schemas and tools
from pydantic_models import (
    ClassificationSchema,
    infoCollectorSchema,
    Booking_slot_checker_schema,
    DatetimeFormatterSchema,
    CancelInfoSchema
)
from tools import query_executer_tool

load_dotenv()

# ---------------- PROMPTS ----------------
classify_prompt = load_prompt("classification_prompt.json")
info_collector_prompt = load_prompt("info_collector_prompt.json")
info_checker_prompt = load_prompt("info_checker_prompt.json")
datetime_formatter_prompt = load_prompt("datetime_formatter_prompt.json") 

# ---------------- LLM ----------------
llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)
llm_classifier = llm.with_structured_output(ClassificationSchema)
llm_info_collector = llm.with_structured_output(infoCollectorSchema)
llm_formatter = llm.with_structured_output(DatetimeFormatterSchema)
llm_cancel_collector = llm.with_structured_output(CancelInfoSchema)

# ---------------- STATE ----------------
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    query_intent: Literal['Book', 'Cancel', 'INFOcollector', 'availability', 'chatbot']
    booker_name: Optional[str]
    num_persons: NotRequired[str]
    booking_time: NotRequired[Optional[str]]
    booking_date: NotRequired[Optional[str]]
    info_completed: NotRequired[Literal['yes', 'no']]
    available_times: NotRequired[list[int]]
    booking_confirm: NotRequired[Literal["yes", "no"]]
    query: NotRequired[str]
    query_operation: NotRequired[Literal['select', 'insert', 'delete']]
    cancel_stage: NotRequired[Literal["collecting", "need_time", "ready"]]

# ---------------- NODES ----------------

def agent(state: ChatState) -> ChatState:
    last_msg = state['messages'][-1].content
    res = llm_classifier.invoke(classify_prompt.format(user_query=last_msg) + " IMPORTANT: Use lowercase intent.")
    m = {"book": "Book", "cancel": "Cancel", "availability": "availability", "infocollector": "INFOcollector", "chatbot": "chatbot"}
    return {"query_intent": m.get(res.intent.lower(), "chatbot")}

def chatbot_node(state: ChatState) -> ChatState:
    response = llm.invoke(state['messages'])
    return {"messages": [response]}

def info_collector_node(state: ChatState) -> ChatState:
    last_msg = state['messages'][-1].content
    info = llm_info_collector.invoke(f"Extract details. JSON format. Message: {last_msg}")
    name = info.booker_name
    if name and len(name.split()) > 2:
        match = re.search(r"(?:name is|i am)\s+([a-zA-Z]+)", last_msg, re.IGNORECASE)
        name = match.group(1) if match else name
    return {
        'booker_name': name if name not in [None, "None"] else state.get('booker_name'),
        'booking_time': info.booking_time if info.booking_time not in [None, "None"] else state.get('booking_time'),
        'booking_date': info.booking_date if info.booking_date not in [None, "None"] else state.get('booking_date'),
        'num_persons': info.num_persons if info.num_persons not in [None, "not mentioned"] else state.get('num_persons')
    }

def info_checker_node(state: ChatState) -> ChatState:
    if not all([state.get('booker_name'), state.get('booking_date'), state.get('booking_time')]):
        response = llm.invoke(info_checker_prompt.format(booker_name=state.get('booker_name'), booking_date=state.get('booking_date'), booking_time=state.get('booking_time')))
        return {'messages': [response], 'info_completed': 'no'}
    dt_info = llm_formatter.invoke(datetime_formatter_prompt.format(booking_date=state['booking_date'], booking_time=state['booking_time']) + " Return JSON.")
    return {'info_completed': 'yes', 'booking_date': dt_info.formatted_date, 'booking_time': dt_info.formatted_time}

def cancel_reservation_node(state: ChatState) -> ChatState:
    last_msg = state['messages'][-1].content
    
    if state.get("cancel_stage") == "need_time":
        dt_info = llm_formatter.invoke(f"Extract time from: {last_msg}. Return JSON.")
        target_time = dt_info.formatted_time
        query = f"SELECT booking_time FROM bookings WHERE booker_name ILIKE '%{state['booker_name']}%' AND booking_date = '{state['booking_date']}' AND booking_time = '{target_time}';"
        return {"query": query, "query_operation": "select", "booking_time": target_time, "cancel_stage": "ready"}

    info = llm_cancel_collector.invoke(f"Extract name and date. MESSAGE: {last_msg}. HINT: The year is 2025.")
    name = info.booker_name or state.get('booker_name')
    raw_date = info.booking_date or state.get('booking_date')

    if not raw_date or raw_date == "null":
        date_match = re.search(r"(\d{1,2}-\d{1,2}-\d{2,4})", last_msg)
        if date_match: raw_date = date_match.group(1)

    if not name or not raw_date:
        return {"messages": [AIMessage(content="I need your name and date to find the booking.")], "cancel_stage": "collecting"}
    
    dt_info = llm_formatter.invoke(f"Format date: {raw_date}. IMPORTANT: The year is 2025. Return JSON.")
    sql_date = dt_info.formatted_date if dt_info.formatted_date else raw_date
    
    # MANUAL YEAR FIX: If the LLM returns 2022, force it to 2025
    if sql_date and sql_date.startswith("2022"):
        sql_date = sql_date.replace("2022", "2025")
    
    safe_name = name.strip().replace("'", "''")
    query = f"SELECT booking_time FROM bookings WHERE booker_name ILIKE '%{safe_name}%' AND booking_date = '{sql_date}';"
    
    print(f"DEBUG SQL: {query}") 
    return {"query": query, "query_operation": "select", "booker_name": name, "booking_date": sql_date, "cancel_stage": "collecting"}

def query_executor_node(state: ChatState) -> ChatState:
    res = query_executer_tool.func(query=state['query'], operation=state['query_operation'])
    return {"messages": [AIMessage(content=f"DB_RAW_DATA: {str(res)}")]}

def checker_node(state: ChatState) -> ChatState:
    msg_content = state["messages"][-1].content
    
    if state.get("query_intent") == "Cancel":
        raw_times = re.findall(r"(\d{2}:\d{2}:\d{2})", msg_content)
        if not raw_times:
            raw_times = re.findall(r"time\((\d+)", msg_content)
            raw_times = [f"{t}:00:00" for t in raw_times]

        if not raw_times:
            return {"messages": [AIMessage(content="❌ No booking found with those details.")], "cancel_stage": "ready"}
        
        unique_times = list(set(raw_times))
        if len(unique_times) > 1 and state.get("cancel_stage") != "ready":
            formatted_times = ", ".join(unique_times)
            return {"messages": [AIMessage(content=f"⚠️ Multiple bookings found at: {formatted_times}. Which time should I cancel?")], "cancel_stage": "need_time"}
        
        target_time = state.get('booking_time') or unique_times[0]
        safe_name = state['booker_name'].strip().replace("'", "''")
        
        del_q = f"DELETE FROM bookings WHERE ctid = (SELECT ctid FROM bookings WHERE booker_name ILIKE '%{safe_name}%' AND booking_date = '{state['booking_date']}' AND booking_time = '{target_time}' LIMIT 1);"
        return {"query": del_q, "query_operation": "delete", "cancel_stage": "ready"}

    # BOOKING LOGIC
    req_hour = int(str(state.get('booking_time', '00')).split(':')[0])
    cap, exists = 0, False
    chunks = re.findall(r"\{[^\}]+\}", msg_content)
    for c in chunks:
        h_m = re.search(r"time\((\d+)", c) or re.search(r"'booking_time':\s*'(\d+)", c)
        if h_m and int(h_m.group(1)) == req_hour:
            c_m = re.search(r"'total_booked':\s*(\d+)", c)
            if c_m: cap = int(c_m.group(1))
            u_m = re.search(r"'user_exists':\s*(\d+)", c)
            if u_m and int(u_m.group(1)) > 0: exists = True
            
    if exists: return {"booking_confirm": "no", "messages": [AIMessage(content="You already have a booking at this time!")]}
    if cap >= 5: return {"booking_confirm": "no", "messages": [AIMessage(content="We are sorry, but all 5 tables are fully booked.")]}
    return {"booking_confirm": "yes"}

def booking_confirm_node(state: ChatState) -> ChatState:
    safe_name = state['booker_name'].replace("'", "''")
    q = f"INSERT INTO bookings (booker_name, num_persons, booking_date, booking_time) VALUES ('{safe_name}', 1, '{state['booking_date']}', '{state['booking_time']}');"
    return {'query': q, 'query_operation': 'insert'}

def final_node(state: ChatState) -> ChatState:
    if state.get("query_operation") == "delete":
        msg = f"✅ One reservation for {state.get('booker_name', 'you')} has been successfully deleted."
    else:
        msg = f"✅ Booking confirmed for {state.get('booker_name', 'you')}!"
    
    return {
        "messages": [AIMessage(content=msg)], 
        "booking_confirm": None, 
        "cancel_stage": "ready",
        "booker_name": None,
        "booking_date": None,
        "booking_time": None
    }

# ---------------- GRAPH ----------------

builder = StateGraph(ChatState)
builder.add_node("Agent", agent)
builder.add_node("chatbot", chatbot_node)
builder.add_node("INFO_Collector", info_collector_node)
builder.add_node("INFO_Checker", info_checker_node)
builder.add_node("Cancel_Reservation", cancel_reservation_node)
builder.add_node("Check_Availability", lambda s: {'query': f"SELECT booking_time, COUNT(*) as total_booked, (SELECT COUNT(*) FROM bookings WHERE booker_name ILIKE '%{s['booker_name']}%' AND booking_date = '{s['booking_date']}' AND booking_time = '{s['booking_time']}') as user_exists FROM bookings WHERE booking_date = '{s['booking_date']}' GROUP BY booking_time;", 'query_operation': 'select'})
builder.add_node("Query_Executor", query_executor_node)
builder.add_node("Checker", checker_node)
builder.add_node("Booking_Confirm", booking_confirm_node)
builder.add_node("Not_Booked", lambda s: {"messages": s.get('messages', [AIMessage(content="Slot full.")])})
builder.add_node("Final_Response", final_node)

builder.add_edge(START, "Agent")
def router(state: ChatState):
    if state.get("cancel_stage") == "need_time": return "Cancel_Reservation"
    if state["query_intent"] == "Cancel": return "Cancel_Reservation"
    if state["query_intent"] in ["Book", "INFOcollector"]: return "INFO_Collector"
    return "chatbot"

builder.add_conditional_edges("Agent", router)
builder.add_edge("chatbot", END)
builder.add_edge("INFO_Collector", "INFO_Checker")
builder.add_conditional_edges("INFO_Checker", lambda s: "Check_Availability" if s.get('info_completed')=='yes' else END)
builder.add_edge("Check_Availability", "Query_Executor")
builder.add_edge("Cancel_Reservation", "Query_Executor")

def executor_routing(state: ChatState):
    return "Final_Response" if state.get('query_operation') in ['insert', 'delete'] else "Checker"

builder.add_conditional_edges("Query_Executor", executor_routing)

def checker_routing(state: ChatState):
    if state.get('query_intent') == 'Cancel':
        return "Query_Executor" if state.get('query_operation') == 'delete' else END
    return "Booking_Confirm" if state.get('booking_confirm') == 'yes' else "Not_Booked"

builder.add_conditional_edges("Checker", checker_routing)
builder.add_edge("Booking_Confirm", "Query_Executor")
builder.add_edge("Final_Response", END)
builder.add_edge("Not_Booked", END)

chatbot = builder.compile(checkpointer=InMemorySaver())