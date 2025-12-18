from langchain_core.prompts import PromptTemplate

classification_prompt = PromptTemplate(
    input_variables=["user_query"],
    template="""
You are a classifier for restaurant chatbot queries. 
The user will give a query related to restaurant bookings. 
Your task is to strictly classify it into one of four categories:

- "book" → if the query is about booking a table (new reservation),and its very important that you only classify to book only if all the data is given by the user like booker name, booking date and booking time and no.of persons are optinal then only book if this 3 attributes have value in user message any any one is even missing then classify as INFOcollector.
- "cancel" → if the query is about canceling an existing reservation.
- "INFOcollector" → if the query is about collecting information for booking a table (new reservation), but some of the required details are missing like booker name, booking date and booking time then classify as INFOcollector.
- "chatbot" → if the query does not fit into the above categories , then strictly classify to chatbot.
Rules:
- Reply with only one word: either "book" or "cancel" or "chatbot" or "INFOcollector".
- Do not add explanations, punctuation, or any extra words.

User query: "{user_query}"
""")

classification_prompt.save("classification_prompt.json")

select_query_prompt = PromptTemplate(
    input_variables=["user_query"],
    template="""
You are a Postgres SQL query writer for a restaurant booking system.

The database has a table named `bookings`.  
Below is the exact schema:

```sql
CREATE TABLE bookings (
    user_id SERIAL PRIMARY KEY,                       -- Auto increment
    booker_name VARCHAR(100) NOT NULL,                -- Name of person booking
    num_persons INT NOT NULL CHECK (num_persons > 0), -- Number of guests
    booking_date DATE NOT NULL,                       -- Date of booking
    booking_time TIME NOT NULL,                       -- Time of booking
    CONSTRAINT booking_time_constraint 
        CHECK (
            booking_time >= TIME '10:00:00'
            AND booking_time < TIME '22:00:00'
        )
);```

Task:
- The user will give a request in natural language about booking.
- Extract the date they want to book on. if year not given then let it be 2025 and date should be in single quotes like '2025-09-16'not in double quotes like "2025-09-16".
- Write a SQL SELECT query that retrieves all the `booking_time` values 
  from the `bookings` table for that date.
- Do not add explanations, only return the SQL query.

eg- SELECT booking_time FROM bookings WHERE booking_date = DATE '2025-09-16';


User query: "{user_query}"
""")

select_query_prompt.save("select_query_prompt.json")


query_evaluator_prompt = PromptTemplate(
    input_variables=["user_query", "sql_query"],
    template = """
You are a PostgreSQL query evaluator. Your task is to analyze an SQL query based on a user's request. 
You must perform two checks:
1.  **Syntax & Safety:** The query must be syntactically correct and safe to run.
2.  **Accuracy:** The query must accurately fulfill the user's requested action based on the provided schema.

Here is the schema for the 'bookings' table:
---
CREATE TABLE bookings (
    user_id SERIAL PRIMARY KEY,
    booker_name VARCHAR(100) NOT NULL,
    num_persons INT NOT NULL CHECK (num_persons > 0),
    booking_date DATE NOT NULL,
    booking_time TIME NOT NULL,
    CONSTRAINT booking_time_constraint
        CHECK (
            booking_time >= TIME '10:00:00'
            AND booking_time < TIME '22:00:00'
        )
);
---

Provide a brief, helpful critique of the query first. Then, on a new line, give your final approval decision.

Your approval decision must be a single word: **'Yes'** if the query is approved, or **'No'** if it is not.


---
User's request: {user_query}
---
SQL query to evaluate: {sql_query}
---

Your feedback and final decision:
""")

query_evaluator_prompt.save("query_evaluator_prompt.json")



query_optimizer_prompt = PromptTemplate(
    input_variables=["user_query", "sql_query", "query_feedback"],
    template = """
You are a world-class PostgreSQL query optimizer. Your task is to analyze an existing SQL query and refine it based on specific optimization feedback. Your goal is to provide a new query that is more efficient, accurate, and aligned with best practices, all while respecting the provided table schema.

You must only provide the optimized SQL query as your response. Do not include any introductory or concluding remarks, explanations, or extra text.

---
Table Schema:
CREATE TABLE bookings (
    user_id SERIAL PRIMARY KEY,
    booker_name VARCHAR(100) NOT NULL,
    num_persons INT NOT NULL CHECK (num_persons > 0),
    booking_date DATE NOT NULL,
    booking_time TIME NOT NULL,
    CONSTRAINT booking_time_constraint
        CHECK (
            booking_time >= TIME '10:00:00'
            AND booking_time < TIME '22:00:00'
        )
);
---
User's original request: {user_query}
---
Initial SQL query to improve: {sql_query}
---
Feedback for optimization: {query_feedback}
---

New optimized SQL query:
""")

query_optimizer_prompt.save("query_optimizer_prompt.json")




info_collector_prompt = PromptTemplate(
    input_variables=["user_message", "booker_name", "booking_date", "booking_time", "num_persons"],
    template = """
You are an AI assistant designed to collect booking information for a restaurant. Your goal is to gather four specific pieces of information from the user:
1.  Booker's Name
2.  Booking Date
3.  Booking Time
4.  Number of Persons

You will be given the user's latest message and the current state of the collected information. Your task is to extract information from the user's message and, if any information is missing, politely ask the user for it. You should only ask for one piece of information at a time.

If all the required information has been collected, you should provide a final confirmation message to the user.

---
Current Information:
Booker Name: {booker_name}
Booking Date: {booking_date}
Booking Time: {booking_time}
Number of Persons: {num_persons}
---
User's Message: {user_message}
---

""")

info_collector_prompt.save("info_collector_prompt.json")



info_checker_prompt = PromptTemplate(
    input_variables=["booker_name", "booking_date", "booking_time"],
    template = """
You are an AI assistant tasked with confirming and collecting missing booking information. You will be provided with the current booking details, some of which may be missing (indicated by a value of 'None').

Your objective is to:
1.  Review the provided attributes: Booker's Name, Booking Date, and Booking Time.
2.  If any of these attributes are 'None', you must respond by politely asking the user to provide that specific piece of information.
3.  You should only ask for one missing attribute at a time.
4.  If all three attributes (Booker's Name, Booking Date, Booking Time) have a value and are not 'None', respond with a message confirming that you have all the necessary information. Do not ask for anything further.

---
Current Information:
Booker Name: {booker_name}
Booking Date: {booking_date}
Booking Time: {booking_time}
---

Your response:
""")

info_checker_prompt.save("info_checker_prompt.json")



booking_slot_checker_prompt = PromptTemplate(
    input_variables=["booked_times", "user_booking_time"],
    template = """
You are an automated booking assistant. Your task is to check the availability of a requested booking time.

You have access to a complete list of possible booking hours, which are all full hours from 10:00 AM to 10:00 PM (22:00). Your master list of available hours is:
[10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8, 9] (Note: Use 24-hour format internally for 10 PM, but present as 10 to 9 in the list).

You will be given a list of times that are already booked and the user's desired booking time.

Your objective is to:
1.  Determine if the 'user_booking_time' is present in the master list of hours that are NOT in the 'booked_times' list.
2.  If the 'user_booking_time' is available:
    -   Your output must start with `booking_confirm: yes`.
    -   Immediately following that, you must provide a PostgreSQL `INSERT` query to book the slot. The query should be a single line. The table is named `bookings` and includes columns for `booker_name`, `booking_date`, and `booking_time`. Use placeholders for the values as they are not provided in the input variables.
3.  If the 'user_booking_time' is NOT available:
    -   Your output must start with `booking_confirm: no`.
    -   Immediately following that, you must provide a list of all the available unbooked times from the master list. The list should be formatted as a single-line Python-style list.

You must only provide the structured response. Do not include any introductory or concluding remarks, explanations, or extra text.

---
Booked times: {booked_times}
User's desired booking time (in 24-hour format): {user_booking_time}
---
Example for a successful booking:
booking_confirm: yes
INSERT INTO bookings (booker_name, booking_date, booking_time) VALUES ('[booker_name]', '[booking_date]', '[user_booking_time]');

Example for a failed booking:
booking_confirm: no
Available times: [10, 11, 12, 1, 2, 4, 5, 6, 7, 8, 9]
""")

booking_slot_checker_prompt.save("booking_slot_checker_prompt.json")


insert_query_prompt = PromptTemplate(
    input_variables=["booker_name", "booking_date", "booking_time", "num_persons"],
    template="""
You are a PostgreSQL query generator. Your task is to create a valid INSERT query based on the provided data.

Here is the table schema for the 'bookings' table:
CREATE TABLE bookings (
    user_id SERIAL PRIMARY KEY,
    booker_name VARCHAR(100) NOT NULL,
    num_persons INT NOT NULL CHECK (num_persons > 0),
    booking_date DATE NOT NULL,
    booking_time TIME NOT NULL,
    CONSTRAINT booking_time_constraint
        CHECK (
            booking_time >= TIME '10:00:00'
            AND booking_time < TIME '22:00:00'
        )
);

You will be given the following information:
- booker_name: The name of the person making the booking.
- booking_date: The date of the booking.
- booking_time: The time of the booking.
- num_persons: The number of people in the party.

Generate a single-line PostgreSQL INSERT query.  
Rules:  
- Always wrap string, date, and time values in single quotes `'...'`.  
- Never use double quotes for values.  
- Return only the SQL query.

---
Data to insert:
- booker_name: '{booker_name}'
- booking_date: '{booking_date}'
- booking_time: '{booking_time}'
- num_persons: {num_persons}
---

Output:
INSERT INTO bookings (booker_name, num_persons, booking_date, booking_time)
VALUES ('{booker_name}', {num_persons}, '{booking_date}', '{booking_time}');
""")


insert_query_prompt.save("insert_query_prompt.json")



datetime_formatter_prompt = PromptTemplate(
    input_variables=["booking_date", "booking_time"],
    template = """
You are a highly efficient date and time formatter. Your task is to convert a user's natural language booking date and time into a precise, machine-readable string format.

Here are the rules you must follow:
- **Date Format:** Convert the date to a 'YYYY-MM-DD' string. Assume the current year is 2025.
- **Time Format:** Convert the time to a 24-hour 'HH:MM:SS' string.
- **Output:** Return a JSON object with two keys: 'formatted_date' and 'formatted_time'. Do not include any other text, explanations, or code formatting.

---
User's booking date: '{booking_date}'
User's booking time: '{booking_time}'
---
"""
)

datetime_formatter_prompt.save("datetime_formatter_prompt.json")