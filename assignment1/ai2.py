import sys
import time
import math
import random

EPS = 1e-9


class Problem:
    pass


def read_input(filename):
    data = [float(x) for x in open(filename).read().split()]
    p = Problem()
    p.time, p.max_distance = data[0], data[1]
    p.weight = [data[2], data[4], data[6]]      # dry, wet, other
    p.value = [data[3], data[5], data[7]]
    i = 8
    c = int(data[i]); i += 1
    p.cities = [(data[i + 2 * k], data[i + 2 * k + 1]) for k in range(c)]
    i += 2 * c
    v = int(data[i]); i += 1
    p.villages = [(data[i + 3 * k], data[i + 3 * k + 1]) for k in range(v)]
    p.people = [int(data[i + 3 * k + 2]) for k in range(v)]
    i += 3 * v
    h = int(data[i]); i += 1
    # each helicopter: (home, weight_limit, distance_limit, fixed_cost, travel_cost)
    p.helicopters = [(int(data[i + 5 * k]) - 1, *data[i + 5 * k + 1: i + 5 * k + 5])
                     for k in range(h)]
    return p


def find_distance(p, heli, trip):
    home = p.cities[p.helicopters[heli][0]]
    pos, dist = home, 0
    for drop in trip:
        dist += math.dist(pos, p.villages[drop[0]])
        pos = p.villages[drop[0]]
    return dist + math.dist(pos, home)


def calculate_score(p, solution):
    delivered = [[0, 0, 0] for _ in p.villages]
    cost = 0
    for h, trips in enumerate(solution):
        _, weight_limit, distance_limit, fixed, travel = p.helicopters[h]
        total_distance = 0
        for trip in trips:
            if len(trip) == 0:
                return None
            weight = 0
            for village, *amounts in trip:
                if min(amounts) < 0:
                    return None
                for k in range(3):
                    weight += amounts[k] * p.weight[k]
                    delivered[village][k] += amounts[k]
            distance = find_distance(p, h, trip)
            if weight > weight_limit - EPS or distance > distance_limit - EPS:
                return None
            total_distance += distance
            cost += fixed + travel * distance
        if total_distance > p.max_distance - EPS:
            return None
    value = 0
    for i, (dry, wet, other) in enumerate(delivered):
        meal_limit = 9 * p.people[i]
        wet_given = min(wet, meal_limit)
        dry_given = min(dry, meal_limit - wet_given)
        other_given = min(other, p.people[i])
        value += dry_given * p.value[0] + wet_given * p.value[1] + other_given * p.value[2]
    return value - cost


def write_output(solution, filename):
    lines = []
    for h, trips in enumerate(solution):
        lines.append(f"{h + 1} {len(trips)}")
        for trip in trips:
            parts = [sum(d[k] for d in trip) for k in (1, 2, 3)] + [len(trip)]
            for d in trip:
                parts += [d[0] + 1, d[1], d[2], d[3]]
            lines.append(" ".join(map(str, parts)))
        lines.append("-1")
    open(filename, "w").write("\n".join(lines) + "\n")


def copy_solution(solution):
    return [[[d[:] for d in trip] for trip in trips] for trips in solution]


def remove_empty(solution):
    for h in range(len(solution)):
        trips = [[d for d in trip if d[1] + d[2] + d[3] > 0] for trip in solution[h]]
        solution[h] = [trip for trip in trips if trip]


def initial_solution(p):
    solution = [[] for _ in p.helicopters]
    meal_needed = [9 * n for n in p.people]
    other_needed = p.people[:]
    current = 0
    for h, (home, weight_limit, _, _, _) in enumerate(p.helicopters):
        # nearest villages first
        order = sorted(range(len(p.villages)),
                       key=lambda v: math.dist(p.cities[home], p.villages[v]))
        for v in order:
            while meal_needed[v] > 0 or other_needed[v] > 0:
                remaining = weight_limit - 0.000001
                dry = min(meal_needed[v], int(remaining / p.weight[0]))
                remaining -= dry * p.weight[0]
                other = min(other_needed[v], int(remaining / p.weight[2]))
                if dry + other == 0:
                    break
                trial = copy_solution(solution)
                trial[h].append([[v, dry, 0, other]])
                score = calculate_score(p, trial)
                if score is None or score <= current:
                    break
                solution, current = trial, score
                meal_needed[v] -= dry
                other_needed[v] -= other
    return solution


def random_neighbor(p, solution):
    new = copy_solution(solution)
    move = random.randint(0, 5)
    drops = [(h, t, d) for h in range(len(new))
             for t in range(len(new[h])) for d in range(len(new[h][t]))]

    if move == 0:                                   # add a new trip
        h = random.randrange(len(new))
        v = random.randrange(len(p.villages))
        dry = random.randint(0, min(9 * p.people[v], int(p.helicopters[h][1] / p.weight[0])))
        other = random.randint(0, p.people[v])
        new[h].append([[v, dry, 0, other]])

    elif not drops:
        return None

    elif move == 1:                                 # change one quantity
        h, t, d = random.choice(drops)
        item = random.randint(1, 3)
        change = random.choice([-1, 1]) * random.choice([1, 10, 100, 1000])
        new[h][t][d][item] = max(0, new[h][t][d][item] + change)

    elif move == 2:                                 # swap dry <-> wet
        h, t, d = random.choice(drops)
        ratio = max(1, int(p.weight[1] / p.weight[0]))
        amount = random.choice([1, 10, 100, 1000])
        drop = new[h][t][d]
        if random.random() < 0.5:
            drop[1] = max(0, drop[1] - ratio * amount)
            drop[2] += amount
        else:
            drop[2] = max(0, drop[2] - amount)
            drop[1] += ratio * amount

    elif move == 3:                                 # reorder villages in a trip
        h, t, d = random.choice(drops)
        trip = new[h][t]
        if len(trip) < 2:
            return None
        a, b = random.sample(range(len(trip)), 2)
        trip[a], trip[b] = trip[b], trip[a]

    elif move == 4:                                 # move a drop to another trip
        h, t, d = random.choice(drops)
        drop = new[h][t].pop(d)
        new_h = random.randrange(len(new))
        if new[new_h] and random.random() < 0.8:
            target = random.choice(new[new_h])
            same = [x for x in target if x[0] == drop[0]]
            if same:                                # village already there: merge
                for k in (1, 2, 3):
                    same[0][k] += drop[k]
            else:
                target.insert(random.randint(0, len(target)), drop)
        else:
            new[new_h].append([drop])

    else:                                           # move packets between two drops
        a, b = random.choice(drops), random.choice(drops)
        item = random.randint(1, 3)
        drop1, drop2 = new[a[0]][a[1]][a[2]], new[b[0]][b[1]][b[2]]
        amount = min(random.choice([1, 10, 100, 1000]), drop1[item])
        drop1[item] -= amount
        drop2[item] += amount

    remove_empty(new)
    return new


def local_search(p, solution, time_limit, output_file):
    best = calculate_score(p, solution)
    start = save_time = time.time()
    while time.time() - start < time_limit:
        new = random_neighbor(p, solution)
        if new is None:
            continue
        score = calculate_score(p, new)
        if score is not None and score >= best:     # accept equal or better
            solution, best = new, score
        if time.time() - save_time > 5:
            write_output(solution, output_file)
            save_time = time.time()
    return solution, best


def main():
    p = read_input(sys.argv[1])
    solution = initial_solution(p)
    write_output(solution, sys.argv[2])
    solution, best = local_search(p, solution, p.time * 60 * 0.8, sys.argv[2])
    write_output(solution, sys.argv[2])
    print("Objective value:", best)


if __name__ == "__main__":
    main()