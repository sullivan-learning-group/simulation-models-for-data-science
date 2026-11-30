"""A minimal Mesa model: agents randomly give money to one another.

Install: pip install "mesa>=3.1,<4" networkx
Run: python mesa_minimal_abm.py
"""

import mesa


class Person(mesa.Agent):
    """An agent with state (wealth) and behavior (step)."""

    def __init__(self, model):
        super().__init__(model)
        self.wealth = 1

    def step(self):
        """Give one unit of wealth to a randomly selected agent."""
        if self.wealth > 0:
            recipient = self.random.choice(self.model.agents)
            self.wealth -= 1
            recipient.wealth += 1


class WealthModel(mesa.Model):
    """The environment that creates, activates, and observes the agents."""

    def __init__(self, number_of_agents=10, seed=1):
        super().__init__(rng=seed)

        # Create the population. Mesa automatically adds agents to self.agents.
        Person.create_agents(self, number_of_agents)

        # Record system-level outcomes after each step.
        self.datacollector = mesa.DataCollector(
            model_reporters={
                "Agents with no money": lambda model: sum(
                    agent.wealth == 0 for agent in model.agents
                ),
                "Total wealth": lambda model: sum(
                    agent.wealth for agent in model.agents
                ),
            }
        )
        self.datacollector.collect(self)  # Initial state

    def step(self):
        """Advance the model one time step in random agent order."""
        self.agents.shuffle_do("step")
        self.datacollector.collect(self)


if __name__ == "__main__":
    model = WealthModel()

    for _ in range(10):
        model.step()

    print("Final agent wealth:", [agent.wealth for agent in model.agents])
    print("\nModel history:")
    print(model.datacollector.get_model_vars_dataframe())
