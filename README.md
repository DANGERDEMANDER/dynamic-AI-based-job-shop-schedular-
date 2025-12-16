# AI-Based Production Scheduling for Smart Manufacturing (OptiFab)

## 📌 Project Overview
This project addresses a **Job-Shop Production Scheduling Problem** for a smart factory named **OptiFab**.
The objective is to design a scheduling system that balances **efficiency, flexibility, and cost**, while handling
**real-world constraints** such as limited operators, machine breakdowns, setup times, and due-date penalties.

The project implements and compares:
1. A **Heuristic-Based Dynamic Scheduling approach (EDD)** using an event-driven simulator.
2. An **AI Optimization approach using Constraint Programming (OR-Tools CP-SAT)** (extendable).

---

## 🏭 Problem Description

### Factory Resources
- **Machines**: M1, M2, M3
- **Shifts**: 2 shifts/day, 8 hours each
- **Daily Capacity**: 16 hours per machine
- **Operators**: Only **2 operators per shift**, so **max 2 machines can run in parallel**

### Products & Routing
Each product follows a predefined machine sequence with:
- Machine-specific processing times
- Setup time per batch

### Orders
Each customer order has:
- Product type
- Quantity
- Due date (days)
- Penalty per day of delay (priority)

---

## 🎯 Objectives
1. Minimize Makespan (completion time of all jobs)
2. Minimize Tardiness and Penalty Cost
3. Maximize Machine Utilization
4. Handle Uncertainty (machine breakdowns & rescheduling)

---

## 🧠 AI Techniques Used

### 1️⃣ Heuristic-Based Dynamic Scheduling (EDD)
- Uses **Earliest Due Date (EDD)** rule for job prioritization
- Event-driven simulation with precedence, operator, and machine constraints
- Supports multi-day execution
- Handles machine breakdowns probabilistically

### 2️⃣ Constraint Programming (OR-Tools CP-SAT)
- Job-Shop Scheduling formulation
- Interval variables, precedence, and no-overlap constraints
- Optimizes makespan and weighted tardiness
- Breakdown handled via expected downtime

---

## ⚙️ Simulator Logic
1. Track current simulation time (continuous, multi-day)
2. Maintain running, completed, and ready operations
3. Assign operations when resources are available
4. Advance time to next completion event
5. Repeat until all operations complete

**Day calculation**:
```
day = current_time // 16
```

---

## 💥 Machine Breakdowns
- Modeled probabilistically in the simulator
- Causes temporary unavailability and delays
- Adds realism and tests robustness

---

## 📊 KPIs
- Makespan (hours/days)
- Completion time per order
- Tardiness and total penalty
- Machine utilization (extendable)

---

## 📁 Project Structure
```
dynamic-job-shop-scheduler/
├── data/
│   ├── machine.csv
│   ├── product.csv
│   └── order.csv
├── dynamic_scheduler.py
├── README.md
└── .gitignore
```

---

## ▶️ How to Run
**Requirements**: Python 3.8+, pandas

Install:
```
pip install pandas
```

Run:
```
python dynamic_scheduler.py
```

---

## 📈 Results
- EDD reduces penalty vs FIFO
- CP-SAT provides optimized benchmark
- Trade-offs discussed via KPIs and Gantt charts

---

## 🏁 Conclusion
Combining **heuristics, simulation, and constraint optimization** provides a practical and scalable solution
for dynamic production scheduling under uncertainty.

---

## 👤 Author
**Aditya Jha**  
B.Tech CSE, DTU
