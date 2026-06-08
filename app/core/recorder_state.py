from __future__ import annotations

from dataclasses import dataclass, field

from app.core.models import Step


@dataclass
class RecorderState:
    status: str = "READY"
    steps: list[Step] = field(default_factory=list)

    def start(self) -> None:
        self.status = "RECORDING"

    def pause(self) -> None:
        if self.status == "RECORDING":
            self.status = "PAUSED"

    def resume(self) -> None:
        if self.status == "PAUSED":
            self.status = "RECORDING"

    def stop(self) -> None:
        self.status = "STOPPED"

    def reset(self) -> None:
        self.status = "READY"
        self.steps.clear()

    def can_capture(self) -> bool:
        return self.status == "RECORDING"

    def add_step(self, step: Step) -> None:
        self.steps.append(step)
        self.renumber_steps()

    def remove_step(self, step_number: int) -> None:
        self.steps = [step for step in self.steps if step.number != step_number]
        self.renumber_steps()

    def renumber_steps(self) -> None:
        for index, step in enumerate(self.steps, start=1):
            step.number = index
