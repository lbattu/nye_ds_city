"""
Created by Leela Krishna Battu on 12/25/2025
"""
from dataclasses import dataclass
from enum import Enum
from pulp import LpProblem, LpMaximize, LpVariable, LpBinary, LpInteger, lpSum, getSolver

class ComponentType(Enum):
    Comet = "C1"
    Peony = "C2"
    Chrys = "C3"
    Willows = "C4"
    Mine = "C5"
    Roman = "C6"
    Crossette = "C7"
    Salute = "C8"

class Category(Enum):
    Aerial = "Aerial"
    Ground = "Ground"

class CrowdType(Enum):
    LowEnergy = "L"
    MellowEnergy = "M"
    HighEnergy = "H"

@dataclass
class Component:
    component_type: ComponentType
    category: Category
    cost_per_batch: int
    num_batches_variable = None
    bin_variable = None

class CrowdSatisfactionPts:

    def __init__(self, crowd_type: CrowdType, comet=0, peony=0, chrys=0, willows=0, mine=0, roman=0, crossette=0,
                 salute=0):
        self.crowd_type = crowd_type
        self.satisfaction_points = {ComponentType.Comet: comet, ComponentType.Peony: peony, ComponentType.Chrys: chrys,
                                    ComponentType.Willows: willows, ComponentType.Mine: mine,
                                    ComponentType.Roman: roman, ComponentType.Crossette: crossette,
                                    ComponentType.Salute: salute}

    def get_pts(self, comp_type: ComponentType):
        return self.satisfaction_points[comp_type]


class ComponentData:

    def __init__(self):
        self.component_dict = {}
        self.component_types = [ComponentType.Comet, ComponentType.Peony, ComponentType.Chrys, ComponentType.Willows,
                                ComponentType.Mine, ComponentType.Roman, ComponentType.Crossette, ComponentType.Salute]
        self.aerial_types = [ComponentType.Comet, ComponentType.Peony, ComponentType.Chrys, ComponentType.Willows]
        self.ground_types = [ComponentType.Mine, ComponentType.Roman, ComponentType.Crossette, ComponentType.Salute]
        low_energy_crowd = CrowdSatisfactionPts(crowd_type=CrowdType.LowEnergy, comet=10, peony=1, chrys=4, willows=2,
                                                mine=10, roman=9, crossette=7, salute=3)
        mel_energy_crowd = CrowdSatisfactionPts(crowd_type=CrowdType.MellowEnergy, comet=4, peony=9, chrys=6, willows=7,
                                                mine=2, roman=0, crossette=5, salute=1)
        high_energy_crowd = CrowdSatisfactionPts(crowd_type=CrowdType.HighEnergy, comet=2, peony=8, chrys=8, willows=8,
                                                 mine=5, roman=1, crossette=4, salute=6)
        self.crowd_pts_dict = {CrowdType.LowEnergy: low_energy_crowd, CrowdType.MellowEnergy: mel_energy_crowd,
                               CrowdType.HighEnergy: high_energy_crowd}

    def add_component(self, comp: Component):
        self.component_dict[comp.component_type] = comp

    def get_component(self, comp_type: ComponentType):
        return self.component_dict[comp_type]

    def get_component_types(self):
        return self.component_types

    def get_bin_variables(self):
        return [comp.bin_variable for comp in self.component_dict.values()]

    def get_bin_variables_for_ground(self):
        return [comp.bin_variable for comp_type, comp in self.component_dict.items() if comp_type in self.ground_types]

    def get_bin_variables_for_aerial(self):
        return [comp.bin_variable for comp_type, comp in self.component_dict.items() if comp_type in self.aerial_types]

    def get_total_cost(self):
        cost_list = []
        for comp in self.component_dict.values():
            num_batches = comp.num_batches_variable
            cost_per_batch = comp.cost_per_batch
            cost_list.append(num_batches * cost_per_batch)
        return lpSum(cost_list)

    def get_total_batches(self):
        return lpSum([comp.num_batches_variable for comp in self.component_dict.values()])

    def get_total_pts_for_crowd_type(self, crowd_type: CrowdType = CrowdType.LowEnergy):
        comp_pts = self.crowd_pts_dict[crowd_type]
        return lpSum([comp.num_batches_variable * comp_pts.get_pts(comp_type) for comp_type, comp in
                      self.component_dict.items()])


component_data = ComponentData()
component_data.add_component(Component(ComponentType.Comet, category=Category.Aerial, cost_per_batch=5000))
component_data.add_component(Component(ComponentType.Peony, category=Category.Aerial, cost_per_batch=8000))
component_data.add_component(Component(ComponentType.Chrys, category=Category.Aerial, cost_per_batch=10000))
component_data.add_component(Component(ComponentType.Willows, category=Category.Aerial, cost_per_batch=12000))
component_data.add_component(Component(ComponentType.Mine, category=Category.Ground, cost_per_batch=4000))
component_data.add_component(Component(ComponentType.Roman, category=Category.Ground, cost_per_batch=3000))
component_data.add_component(Component(ComponentType.Crossette, category=Category.Ground, cost_per_batch=6000))
component_data.add_component(Component(ComponentType.Salute, category=Category.Ground, cost_per_batch=2000))

problem = LpProblem("nye_plan", LpMaximize)
pts = LpVariable("sat_points", 0)

problem += (pts, "objective")

max_batches_per_component = 2

for component_type in component_data.component_types:
    bin_variable = LpVariable(f"bin_{component_type.value}", cat=LpBinary)
    num_batches_per_component = LpVariable(f"num_{component_type.value}", lowBound=0, upBound=max_batches_per_component,
                                           cat=LpInteger)
    problem += num_batches_per_component <= bin_variable * max_batches_per_component
    problem += num_batches_per_component >= bin_variable
    component = component_data.get_component(component_type)
    component.num_batches_variable = num_batches_per_component
    component.bin_variable = bin_variable

# at least 6 types
diff_types = component_data.get_bin_variables()
problem += lpSum(diff_types) >= 6
# at least 3 aerial
aerial_types = component_data.get_bin_variables_for_aerial()
problem += lpSum(aerial_types) >= 3
# at least 3 ground
ground_types = component_data.get_bin_variables_for_ground()
problem += lpSum(ground_types) >= 3
# total budget constraint
problem += component_data.get_total_cost() <= 65000
problem += component_data.get_total_batches() == 12
low_energy_crowd_pts = component_data.get_total_pts_for_crowd_type(CrowdType.LowEnergy)
problem += pts <= low_energy_crowd_pts
mel_energy_crowd_pts = component_data.get_total_pts_for_crowd_type(CrowdType.MellowEnergy)
problem += pts <= mel_energy_crowd_pts
high_energy_crowd_pts = component_data.get_total_pts_for_crowd_type(CrowdType.HighEnergy)
problem += pts <= high_energy_crowd_pts

solver = getSolver('PULP_CBC_CMD')
solver.keepFiles = True
problem.solve(solver=solver)
problem.writeLP("nye_ds_city.lp")
print("Status:", LpProblem.solve(problem))
print("Solver:", problem.solver)
print("Optimal value:", problem.objective.value())
for v in problem.variables():
    print(v.name, "=", v.varValue)
