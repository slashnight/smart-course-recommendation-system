import heapq
import time
from collections import deque
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional


@dataclass(frozen=True)
class SearchState:
    """Immutable search state: frozenset of completed course names."""
    completed: frozenset


@dataclass(order=True)
class SearchNode:
    priority: int
    state: SearchState = field(compare=False)
    path: List[str] = field(compare=False)


class AIEngine:
    def __init__(self, courses_data: List[Dict], job_requirements: Dict):
        self.courses: Dict[str, Dict] = {c["name"]: c for c in courses_data}
        self.job_requirements = job_requirements

    # ── Skill Mark Computation ────────────────────────────────────────────────

    def compute_skill_marks(self, state: SearchState, initial_marks: Dict[str, int]) -> Dict[str, int]:
        """
        Compute effective skill marks by starting from initial_marks and
        applying the output_mark of each completed course.
        """
        marks = dict(initial_marks)
        for course_name in state.completed:
            course = self.courses[course_name]
            skill = course["teaches"]
            marks[skill] = max(marks.get(skill, 0), course["output_mark"])
        return marks

    # ── Action & Goal Logic ───────────────────────────────────────────────────

    def get_available_actions(self, state: SearchState, initial_marks: Dict[str, int]) -> List[str]:
        """Return courses not yet completed whose prerequisite skills are met."""
        current_marks = self.compute_skill_marks(state, initial_marks)
        actions = []
        for name, course in self.courses.items():
            if name in state.completed:
                continue
            # Unlock check: all prerequisite skill marks must be satisfied
            if all(current_marks.get(skill, 0) >= min_mark
                   for skill, min_mark in course["prerequisites"].items()):
                # Only include if it would actually improve a skill
                skill = course["teaches"]
                if course["output_mark"] > current_marks.get(skill, 0):
                    actions.append(name)
        return actions

    def is_goal(self, state: SearchState, career_goal: str, initial_marks: Dict[str, int]) -> bool:
        """Return True if all required skills for the career goal meet their target marks."""
        current_marks = self.compute_skill_marks(state, initial_marks)
        required = self.job_requirements.get(career_goal, {})
        return all(current_marks.get(skill, 0) >= mark for skill, mark in required.items())

    def get_cost(self, course_name: str) -> int:
        """Difficulty-based step cost."""
        diff = self.courses[course_name]["difficulty"]
        return {"easy": 1, "medium": 2, "hard": 3}.get(diff, 2)

    def heuristic(self, state: SearchState, career_goal: str, initial_marks: Dict[str, int]) -> int:
        """
        Admissible heuristic: count of skill gaps remaining.
        (Each gap requires at least 1 more course.)
        """
        current_marks = self.compute_skill_marks(state, initial_marks)
        required = self.job_requirements.get(career_goal, {})
        return sum(1 for skill, mark in required.items()
                   if current_marks.get(skill, 0) < mark)

    # ── Search ────────────────────────────────────────────────────────────────

    def search(
        self,
        initial_marks: Dict[str, int],
        career_goal: str,
        algorithm: str,
    ) -> Tuple[Optional[List[str]], int, int, str]:
        """
        Find the minimum course sequence to achieve all career goal skill requirements.

        Supported algorithms: BFS, DFS, UCS, Greedy, A*

        Returns: (path, num_steps, total_cost, effort_label)
                 or (None, 0, 0, '') if no path found.
        """
        start_state = SearchState(frozenset())

        # Already at goal?
        if self.is_goal(start_state, career_goal, initial_marks):
            return ([], 0, 0, "None needed")

        explored: set = {start_state}

        if algorithm in ("BFS", "DFS"):
            frontier: deque = deque([(start_state, [])])
        else:
            frontier_pq: list = []
            heapq.heappush(frontier_pq, SearchNode(0, start_state, []))

        while True:
            # Pick next node
            if algorithm in ("BFS", "DFS"):
                if not frontier:
                    break
                current_state, path = (frontier.popleft() if algorithm == "BFS"
                                       else frontier.pop())
            else:
                if not frontier_pq:
                    break
                node = heapq.heappop(frontier_pq)
                current_state, path = node.state, node.path

            # Goal check
            if self.is_goal(current_state, career_goal, initial_marks):
                total_cost = sum(self.get_cost(c) for c in path)
                effort_label = ("Low" if total_cost <= 4
                                else "Moderate" if total_cost <= 8
                                else "High")
                return (path, len(path), total_cost, effort_label)

            # Expand
            actions = sorted(self.get_available_actions(current_state, initial_marks))
            for action in actions:
                new_state = SearchState(frozenset(current_state.completed | {action}))
                if new_state in explored:
                    continue
                explored.add(new_state)
                new_path = path + [action]

                if algorithm in ("BFS", "DFS"):
                    frontier.append((new_state, new_path))
                else:
                    cost_so_far = sum(self.get_cost(c) for c in new_path)
                    if algorithm == "UCS":
                        priority = cost_so_far
                    elif algorithm == "Greedy":
                        priority = self.heuristic(new_state, career_goal, initial_marks)
                    elif algorithm == "A*":
                        priority = cost_so_far + self.heuristic(new_state, career_goal, initial_marks)
                    else:
                        priority = cost_so_far
                    heapq.heappush(frontier_pq, SearchNode(priority, new_state, new_path))

        return (None, 0, 0, "")

    # ── CSP Scheduling ────────────────────────────────────────────────────────

    def csp_scheduling(
        self,
        needed_courses: List[str],
        initial_marks: Dict[str, int],
        max_semesters: int = 4,
    ) -> Tuple[Optional[Dict[str, int]], str]:
        """
        Backtracking CSP to assign each needed course a semester (1..max_semesters).

        Constraints:
        - All prerequisite skills for a course must be met by courses in earlier semesters
          (or by the student's initial marks).
        - Max 2 hard courses per semester.
        """

        def marks_up_to_sem(assignment: Dict[str, int], before_sem: int) -> Dict[str, int]:
            """Compute skill marks from initial_marks + courses assigned before before_sem."""
            marks = dict(initial_marks)
            for cname, sem in assignment.items():
                if sem < before_sem:
                    course = self.courses[cname]
                    skill = course["teaches"]
                    marks[skill] = max(marks.get(skill, 0), course["output_mark"])
            return marks

        def is_consistent(var: str, value: int, assignment: Dict[str, int]) -> bool:
            course = self.courses[var]
            # Prerequisites must be satisfied by courses scheduled before this semester
            prereq_marks = marks_up_to_sem(assignment, value)
            for skill, min_mark in course["prerequisites"].items():
                if prereq_marks.get(skill, 0) < min_mark:
                    return False
            # Max 2 hard courses per semester
            if course["difficulty"] == "hard":
                hard_in_sem = sum(
                    1 for c, s in assignment.items()
                    if s == value and self.courses[c]["difficulty"] == "hard"
                )
                if hard_in_sem >= 2:
                    return False
            return True

        def select_variable(assignment: Dict[str, int]) -> str:
            """Pick unassigned variable whose prerequisites are already resolvable."""
            unassigned = [c for c in needed_courses if c not in assignment]
            # Prefer courses whose prereqs are met by initial marks or already-assigned courses
            all_marks = marks_up_to_sem(assignment, 99)
            for c in unassigned:
                course = self.courses[c]
                if all(all_marks.get(skill, 0) >= m
                       for skill, m in course["prerequisites"].items()):
                    return c
            return unassigned[0]

        def backtrack(assignment: Dict[str, int]) -> Optional[Dict[str, int]]:
            if len(assignment) == len(needed_courses):
                return assignment
            var = select_variable(assignment)
            for value in range(1, max_semesters + 1):
                if is_consistent(var, value, assignment):
                    assignment[var] = value
                    result = backtrack(assignment)
                    if result is not None:
                        return result
                    del assignment[var]
            return None

        schedule = backtrack({})
        if schedule:
            return schedule, "Schedule generated successfully."
        return None, "Could not build a valid schedule within constraints. Try increasing semesters."
