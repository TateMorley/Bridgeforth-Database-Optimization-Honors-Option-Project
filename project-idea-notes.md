# Project idea notes

## High Level

- Build a simulator that drives a database with a realistic concurrent workload, then run and document a series of performance tuning experiments on the results.
- Simulate a realistic concurrent workload against a database and document a series of performance tuning experiments

## Goals:

[1.] Create and optimize a database in a simulation
[2.] Provide detailed analysis *(to help prepare for gamedays)*
[3.] Prepare more food *(help prepare for gameday)*

### Story

JMU Bridgeforth stadium concessions simulator:

- Seats 25,000
  - Typically even more than that are counted on a game day
- Several concessions stands
  - 5-6 1st floor
  - 4-5 2nd floor
  - Sell snack, beer, or full on food (hot dogs, pretzels, burgers, etc.)
- Create/test a solution that allows spectators to order food and pick it up
  - Beat the line
  - Maybe even have delievered to their section???
- Database system should handle stages of completion
- Should handle inventory
  - Raw vs finished goods
- handle sales
- handle out-of-stock options
- allow for both walk-up and mobile orders
- *Note that the customer only cares about getting the food*
  - Should work to optimize mostly the data flow, and, in turn, the customer

#### Resources that could aid in project development:

- https://www.postgresql.org/docs/current/runtime-config.html