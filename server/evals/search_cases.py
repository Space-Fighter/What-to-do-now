"""A small memory, and questions with a piece of the text that should be found."""

NOTES = """My brain is slow in the early afternoon, usually until about four
Skipped the gym because my left knee hurts when I squat
Prof. Rao said the quiz on Friday is only on transactions
Mom's birthday is on 12 March, she wants a video call
The library closes at 9 pm on weekdays and at 5 pm on Sundays
Had fever and stayed in bed the whole Sunday
Graph problems take me about twice as long as array problems
I study better in the hostel common room than in my own room
Rahul and I solve contest problems together on Saturday nights
Do not schedule anything during India cricket matches
The bus to college takes 40 minutes in the morning and 25 at night
Internship applications for summer open in the first week of February
I get a headache if I look at the screen for more than two hours
Paid the hostel fee, the next one is due in July
Dynamic programming on trees is still my weakest topic
The mess serves breakfast only until 9:15
Doctor said to sleep at least seven hours and drink more water
Lost my ID card, the new one costs 200 rupees at the admin office
Placement test on 20 January has three coding questions in 90 minutes
Coffee after 6 pm keeps me awake until two""".split("\n")

FILES = {
    "DBMS syllabus": """Database Management Systems, semester 5, code CS-501. Prof. Rao, room 204.
Unit 1: the relational model, keys, relational algebra and tuple calculus.
Unit 2: SQL, joins, nested queries, views and triggers.
Unit 3: functional dependencies, lossless decomposition, normal forms from 1NF to BCNF.
Unit 4: transactions, ACID, serializability, two-phase locking, deadlocks between transactions.
Unit 5: B+ trees, hashing, query processing and cost estimates.
Marks: internal 40, final exam 60. The lab counts 15 of the internal marks.
Books: Silberschatz, Korth and Sudarshan, seventh edition.""",
    "Operating systems syllabus": """Operating Systems, semester 5, code CS-502. Prof. Mehta, room 110.
Unit 1: processes, threads, system calls and the boot sequence.
Unit 2: CPU scheduling, round robin, priority and multilevel queues.
Unit 3: semaphores, monitors, the dining philosophers, deadlock detection and the banker's algorithm.
Unit 4: paging, segmentation, page replacement with LRU and FIFO, thrashing.
Unit 5: file systems, inodes, RAID and disk scheduling.
Marks: internal 30, final exam 70. Two programming assignments in C are required.""",
    "Course handbook": """Attendance below 75 percent means that you may not sit the final exam.
A medical certificate must reach the office within three working days.
Form ZX-81 must be signed by the head of department for a leave of absence.
A failed subject can be repeated once in the supplementary exam in June.
Copied assignments get zero marks, and the second time the case goes to the dean.
Project groups have three or four students and are fixed by 31 January.
The project report has at least 40 pages and is handed in as a PDF.
Laptops are allowed in lectures, phones are not.""",
    "Hostel rules": """The gate closes at 10:30 pm. Late entry needs a call to the warden.
Visitors may stay in the common room until 8 pm.
The laundry works on Tuesday and Friday, bags are collected at 7 am.
Heaters and irons are not allowed in the rooms.
The gym in block C is open from 6 to 9 in the morning and from 5 to 10 in the evening.
Report broken things with the QR code at the reception.""",
    "Striver sheet plan": """Week 1: arrays and hashing, 25 problems.
Week 2: binary search and two pointers, 30 problems.
Week 3: linked lists, stacks and queues, 28 problems.
Week 4: trees and binary search trees, 35 problems.
Week 5: graphs, BFS, DFS, shortest paths, 32 problems.
Week 6: dynamic programming, knapsack, subsequences, 40 problems.
Revise the marked problems every Sunday.""",
}

QUESTIONS = [  # (question, words that only the right piece contains)
    ("When am I tired after lunch?", "brain is slow"),
    ("Why did I miss my workout?", "left knee"),
    ("What is tested this Friday?", "only on transactions"),
    ("When should I ring my mother?", "12 March"),
    ("How late can I borrow books at the weekend?", "library closes"),
    ("Was I ill recently?", "Had fever"),
    ("Which kind of problem needs more time?", "twice as long"),
    ("Where do I concentrate best?", "common room than"),
    ("Who do I practise competitive programming with?", "Rahul"),
    ("Which sport do I never want to miss?", "cricket"),
    ("How long is my commute?", "40 minutes in the morning"),
    ("When can I apply for a summer job?", "Internship applications"),
    ("How long can I work on the computer?", "headache"),
    ("When do I have to pay for my room again?", "due in July"),
    ("What am I bad at?", "weakest topic"),
    ("What is the latest time to eat in the morning?", "until 9:15"),
    ("How much sleep do I need?", "seven hours"),
    ("What does a replacement card cost?", "200 rupees"),
    ("How is the placement test structured?", "three coding questions"),
    ("Can I drink an espresso in the evening?", "Coffee after 6"),
    ("CS-501", "code CS-501"),
    ("ZX-81", "Form ZX-81"),
    ("What does CS-502 cover?", "code CS-502"),
    ("Which unit has BCNF?", "1NF to BCNF"),
    ("banker's algorithm", "dining philosophers"),
    ("LRU", "page replacement"),
    ("What happens if I miss too many lectures?", "Attendance below 75"),
    ("I was sick, what do I have to hand in?", "medical certificate"),
    ("What if I fail a course?", "supplementary exam"),
    ("How many people can be in a project team?", "Project groups"),
    ("How long must the report be?", "40 pages"),
    ("What time do I have to be back at night?", "gate closes"),
    ("When can I wash my clothes?", "laundry"),
    ("Is the gym open early in the morning?", "gym in block C"),
    ("May friends come over?", "Visitors"),
    ("How do I get a broken lamp fixed?", "broken things"),
    ("What do I practise in week 5?", "Week 5: graphs"),
    ("When do I do knapsack?", "knapsack"),
    ("Silberschatz", "Silberschatz"),
    ("How are the DBMS marks split?", "The lab counts 15"),
]
