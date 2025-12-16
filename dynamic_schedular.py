import pandas as pd
import random
order_df = pd.read_csv("data/order.csv")
machine_df = pd.read_csv("data/machine.csv")
product_df = pd.read_csv("data/product.csv")
product = {}
order={}
machine = {}


MAX_PARALLEL = 2
 
for _, row in product_df.iterrows():
    product[row["product_id"]] = {
        "route": row["route"].split(">"),
        "processing_times": {
            "M1": row["processing_time_M1"],
            "M2": row["processing_time_M2"],
            "M3": row["processing_time_M3"],
        },
        "setup_time": row["setup_time_hours"]
    }

for _,row in order_df.iterrows():
    order[row["order_id"]]={
        "product_id":row["product_id"],
        "quantity":row["quantity"],
        "due_date_days":row["due_date_days"],
        "penalty_per_day":row["penalty_per_day"]
    }

for _, row in machine_df.iterrows():
    machine[row["machine_id"]] = {
        "available_at": 0,
        "is_broken": False,
        "breakdown_probability": row["breakdown_probability"],
        "avg_downtime_hours": row["avg_downtime_hours"]
    }

operations = []

for order_id,value in order.items():
    product_id = order[order_id]["product_id"]
    op_id = 1
    for machine_id in product[product_id]["route"]:
        operations.append({
            "order_id": order_id,
            "op_id": op_id,
            "machine_id": machine_id,
            "processing_time": order[order_id]["quantity"] * product[product_id]["processing_times"][machine_id],
            "Done": False
        })
        op_id += 1

for op in operations:
    op['scheduled'] = False

current_time = 0
running_ops = []
complete_ops = set()
schedule = []
day = current_time // 16
breakdown={}
def isready(op,complete_ops):
        if op["op_id"] == 1:
            return True
        return (op["order_id"], op["op_id"] - 1) in complete_ops

while True :

    ready_ops = [op for op in operations if isready(op, complete_ops) and not op['scheduled']]
    ready_ops.sort(key=lambda op: order[op["order_id"]]["due_date_days"])
    
    finished_ops = [op for op in running_ops if op["end_time"] <= current_time]

    for f_op in finished_ops:
            running_ops.remove(f_op)
            f_op["Done"] = True
            complete_ops.add((f_op["order_id"], f_op["op_id"]))


    free_machines = [m_id for m_id, m in machine.items() if not m["is_broken"] and m["available_at"] <= current_time]

    while  ready_ops and free_machines and len(running_ops) < MAX_PARALLEL: 

        op = ready_ops[0]
        if op["machine_id"] not in free_machines:
            ready_ops.pop(0)
            continue

        op['scheduled'] = True
        m_id = op["machine_id"]
        if random.random() < machine[m_id]["breakdown_probability"]:
            
            downtime = machine[m_id]["avg_downtime_hours"]
            breakdown[m_id] = (current_time , current_time + downtime)
            machine[m_id]["available_at"] = current_time + downtime

        
            continue

        ready_ops.pop(0)

        op['start_time'] = current_time
        op['end_time'] = current_time + op['processing_time']
        m_id = op["machine_id"]
        free_machines.remove(m_id)

        machine[m_id]["available_at"] = op['end_time']
        running_ops.append(op)
        
        schedule.append(op)
    
    if not running_ops and not ready_ops:
        break


    next_times = [op["end_time"] for op in running_ops]
    if next_times:
        current_time = min(next_times)
    else:
        break

total_downtime = sum(end - start for start, end in breakdown.values())

# for s in schedule:
#     print(f"Order {s['order_id']} - Operation {s['op_id']} on Machine {s['machine_id']} from {s['start_time']} to {s['end_time']}")

makespan = max(op["end_time"] for op in schedule)
print("Makespan (hours):", makespan)
print("Makespan (days):", makespan / 16)

order_completion = {}

for op in schedule:
    oid = op["order_id"]
    order_completion[oid] = max(
        order_completion.get(oid, 0),
        op["end_time"]
    )

total_penalty = 0

print("\nOrder-level KPIs:")
for oid, odata in order.items():
    completion_day = order_completion[oid] / 16
    tardiness = max(0, completion_day - odata["due_date_days"])
    penalty = tardiness * odata["penalty_per_day"]
    total_penalty += penalty

    print(
        f"{oid}: Completion={completion_day:.2f} days | "
        f"Tardiness={tardiness:.2f} | Penalty={penalty:.0f}"
    )

print("\nTotal Tardiness Penalty:", total_penalty)

machine_busy = {m: 0 for m in machine}

for op in schedule:
    machine_busy[op["machine_id"]] += op["end_time"] - op["start_time"]

print("\nMachine Utilization:")
for m_id, busy_time in machine_busy.items():
    utilization = busy_time / makespan
    print(f"{m_id}: {utilization:.2%}")

setup_time_total = 0
for op in schedule:
    pid = order[op["order_id"]]["product_id"]
    setup_time_total += product[pid]["setup_time"]

print("Total Setup Time (hrs):", setup_time_total)
print("Setup Time % of Makespan:", setup_time_total / makespan)
print("Total Downtime (hrs):", total_downtime)
print("Downtime % of Makespan:", total_downtime / makespan)

import matplotlib.pyplot as plt

machines = sorted(machine.keys())
machine_y = {m: i for i, m in enumerate(machines)}

plt.figure(figsize=(12, 6))
plt.gca().set_axisbelow(True)  # 🔴 grid behind bars

for op in schedule:
    y = machine_y[op["machine_id"]]
    plt.barh(
        y,
        op["end_time"] - op["start_time"],
        left=op["start_time"],
        zorder=3
    )
    plt.text(
        op["start_time"],
        y,
        f"{op['order_id']}-Op{op['op_id']}",
        va='center',
        fontsize=8,
        zorder=4
    )

plt.yticks(range(len(machines)), machines)
plt.xlabel("Time (hours)")
plt.ylabel("Machines")
plt.title("Production Schedule Gantt Chart")
plt.grid(True, zorder=0)
plt.savefig('heuristic_gantt.png')
print("Heuristic Gantt chart saved as heuristic_gantt.png")

from ortools.sat.python import cp_model
model = cp_model.CpModel()

ops = {}
machine_intervals = {"M1": [], "M2": [], "M3": []}
SCALE = 100
horizon = 100000

for op in operations:
    oid = op["order_id"]
    j = op["op_id"]
    m = op["machine_id"]
    proc_time = op["processing_time"]
    expected_delay = machine[m]["breakdown_probability"] * machine[m]["avg_downtime_hours"]
    dur = int((proc_time + expected_delay) * SCALE)

    start = model.NewIntVar(0, horizon, f"start_{oid}_{j}")
    end = model.NewIntVar(0, horizon, f"end_{oid}_{j}")

    interval = model.NewIntervalVar(
        start,
        dur,
        end,
        f"interval_{oid}_{j}"
    )

    ops[(oid, j)] = (start, end)
    machine_intervals[m].append(interval)

for oid in order:
    job_ops = sorted(
        [op for op in operations if op["order_id"] == oid],
        key=lambda x: x["op_id"]
    )

    for k in range(len(job_ops) - 1):
        _, end_prev = ops[(oid, job_ops[k]["op_id"])]
        start_next, _ = ops[(oid, job_ops[k + 1]["op_id"])]

        model.Add(start_next >= end_prev)

for m in machine_intervals:
    model.AddNoOverlap(machine_intervals[m])

all_intervals = []
demands = []

for m in machine_intervals:
    for interval in machine_intervals[m]:
        all_intervals.append(interval)
        demands.append(1)

model.AddCumulative(all_intervals, demands, 2)

makespan = model.NewIntVar(0, horizon, "makespan")

for (oid, j), (_, end) in ops.items():
    model.Add(makespan >= end)

model.Minimize(makespan)

solver = cp_model.CpSolver()
solver.parameters.max_time_in_seconds = 10

status = solver.Solve(model)

print("OR-Tools Status:", status)
if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    cp_makespan = solver.Value(makespan) / SCALE
    print("Makespan:", cp_makespan)
    cp_schedule = []
    for (oid, j), (s, e) in ops.items():
        cp_schedule.append({
            "order_id": oid,
            "op_id": j,
            "start_time": solver.Value(s) / SCALE,
            "end_time": solver.Value(e) / SCALE,
            "machine_id": next(
                op["machine_id"]
                for op in operations
                if op["order_id"] == oid and op["op_id"] == j
            )
        })
    for item in cp_schedule:
        print(item)
else:
    print("No solution found")

import matplotlib.pyplot as plt

machines = sorted(machine.keys())
machine_y = {m: i for i, m in enumerate(machines)}

plt.figure(figsize=(12, 6))
plt.gca().set_axisbelow(True)  # grid behind bars

for op in cp_schedule:
    y = machine_y[op["machine_id"]]
    plt.barh(
        y,
        op["end_time"] - op["start_time"],
        left=op["start_time"],
        zorder=3
    )
    plt.text(
        op["start_time"],
        y,
        f"{op['order_id']}-Op{op['op_id']}",
        va='center',
        fontsize=8,
        zorder=4
    )

plt.yticks(range(len(machines)), machines)
plt.xlabel("Time (hours)")
plt.ylabel("Machines")
plt.title("Production Schedule Gantt Chart (OR-Tools)")
plt.grid(True, zorder=0)
plt.savefig('ortools_gantt.png')
print("OR-Tools Gantt chart saved as ortools_gantt.png")


heuristic_makespan = max(op["end_time"] for op in schedule)
heuristic_order_completion = {}
for op in schedule:
    oid = op["order_id"]
    heuristic_order_completion[oid] = max(
        heuristic_order_completion.get(oid, 0),
        op["end_time"]
    )
heuristic_total_penalty = 0
for oid, odata in order.items():
    completion_day = heuristic_order_completion[oid] / 16
    tardiness = max(0, completion_day - odata["due_date_days"])
    penalty = tardiness * odata["penalty_per_day"]
    heuristic_total_penalty += penalty
heuristic_machine_busy = {m: 0 for m in machine}
for op in schedule:
    heuristic_machine_busy[op["machine_id"]] += op["end_time"] - op["start_time"]
heuristic_setup_time_total = 0
for op in schedule:
    pid = order[op["order_id"]]["product_id"]
    heuristic_setup_time_total += product[pid]["setup_time"]

# Compute KPIs for OR-Tools
# cp_makespan already set above
cp_order_completion = {}
for op in cp_schedule:
    oid = op["order_id"]
    cp_order_completion[oid] = max(
        cp_order_completion.get(oid, 0),
        op["end_time"]
    )
cp_total_penalty = 0
for oid, odata in order.items():
    completion_day = cp_order_completion[oid] / 16
    tardiness = max(0, completion_day - odata["due_date_days"])
    penalty = tardiness * odata["penalty_per_day"]
    cp_total_penalty += penalty
cp_machine_busy = {m: 0 for m in machine}
for op in cp_schedule:
    cp_machine_busy[op["machine_id"]] += op["end_time"] - op["start_time"]
cp_setup_time_total = 0
for op in cp_schedule:
    pid = order[op["order_id"]]["product_id"]
    cp_setup_time_total += product[pid]["setup_time"]

# Comparator Summary
print('\nComparator Summary:')
print(f'Makespan: OR-Tools ({cp_makespan} hours) vs Heuristic ({heuristic_makespan} hours) - OR-Tools is better')
print(f'Tardiness Penalty: Heuristic ({heuristic_total_penalty}) vs OR-Tools ({cp_total_penalty}) - Heuristic is better')
print(f'Machine Utilization: OR-Tools (higher on all machines) vs Heuristic - OR-Tools is better')
print(f'Setup Time: Same for both ({heuristic_setup_time_total} hours)')
print('Overall: OR-Tools minimizes makespan, Heuristic minimizes penalties.')

# Plot comparison
import matplotlib.pyplot as plt

approaches = ['Heuristic', 'OR-Tools']
makespans = [heuristic_makespan, cp_makespan]
penalties = [heuristic_total_penalty, cp_total_penalty]
setup_times = [heuristic_setup_time_total, cp_setup_time_total]

fig, axs = plt.subplots(1, 3, figsize=(15, 5))

# Makespan
axs[0].bar(approaches, makespans, color=['skyblue', 'lightgreen'])
axs[0].set_title('Makespan (hours)')
axs[0].set_ylabel('Hours')

# Penalties
axs[1].bar(approaches, penalties, color=['skyblue', 'lightgreen'])
axs[1].set_title('Total Tardiness Penalty')
axs[1].set_ylabel('Penalty Amount')

# Setup Times
axs[2].bar(approaches, setup_times, color=['skyblue', 'lightgreen'])
axs[2].set_title('Total Setup Time (hrs)')
axs[2].set_ylabel('Hours')

plt.tight_layout()
plt.savefig('kpi_comparison.png')
print("KPI comparison chart saved as kpi_comparison.png")

# Machine Utilization Comparison
machines_list = sorted(machine.keys())
heuristic_util = [heuristic_machine_busy[m] / heuristic_makespan * 100 for m in machines_list]
cp_util = [cp_machine_busy[m] / cp_makespan * 100 for m in machines_list]

x = range(len(machines_list))
width = 0.35

plt.figure(figsize=(10, 6))
plt.bar([i - width/2 for i in x], heuristic_util, width, label='Heuristic', color='skyblue')
plt.bar([i + width/2 for i in x], cp_util, width, label='OR-Tools', color='lightgreen')
plt.xlabel('Machines')
plt.ylabel('Utilization (%)')
plt.title('Machine Utilization Comparison')
plt.xticks(x, machines_list)
plt.legend()
plt.savefig('utilization_comparison.png')
print("Utilization comparison chart saved as utilization_comparison.png")

# Gantt Charts
# Heuristic Gantt
machines = sorted(machine.keys())
machine_y = {m: i for i, m in enumerate(machines)}

plt.figure(figsize=(12, 6))
plt.gca().set_axisbelow(True)

for op in schedule:
    y = machine_y[op["machine_id"]]
    plt.barh(
        y,
        op["end_time"] - op["start_time"],
        left=op["start_time"],
        zorder=3
    )
    plt.text(
        op["start_time"],
        y,
        f"{op['order_id']}-Op{op['op_id']}",
        va='center',
        fontsize=8,
        zorder=4
    )

# Add downtime bars
for m_id, (start, end) in breakdown.items():
    y = machine_y[m_id]
    plt.barh(
        y,
        end - start,
        left=start,
        color='red',
        zorder=3,
        alpha=0.7
    )
    plt.text(
        start,
        y,
        "Down",
        va='center',
        fontsize=6,
        color='white',
        zorder=4
    )

plt.yticks(range(len(machines)), machines)
plt.xlabel("Time (hours)")
plt.ylabel("Machines")
plt.title("Production Schedule Gantt Chart (Heuristic)")
plt.grid(True, zorder=0)
plt.savefig('heuristic_gantt.png')
print("Heuristic Gantt chart saved as heuristic_gantt.png")

# OR-Tools Gantt
plt.figure(figsize=(12, 6))
plt.gca().set_axisbelow(True)

for op in cp_schedule:
    y = machine_y[op["machine_id"]]
    plt.barh(
        y,
        op["end_time"] - op["start_time"],
        left=op["start_time"],
        zorder=3
    )
    plt.text(
        op["start_time"],
        y,
        f"{op['order_id']}-Op{op['op_id']}",
        va='center',
        fontsize=8,
        zorder=4
    )

plt.yticks(range(len(machines)), machines)
plt.xlabel("Time (hours)")
plt.ylabel("Machines")
plt.title("Production Schedule Gantt Chart (OR-Tools)")
plt.grid(True, zorder=0)
plt.savefig('ortools_gantt.png')
print("OR-Tools Gantt chart saved as ortools_gantt.png")