"""TraceAI spans exported in memory only. Never export phone numbers, addresses or messages."""

from contextlib import contextmanager
from time import perf_counter_ns


class Trace:
    def __init__(self, enabled=False):
        self.steps = []
        self.records = []
        self.provider = None
        if enabled:
            from fi_instrumentation import FITracer
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.trace.export import SimpleSpanProcessor
            from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
                InMemorySpanExporter,
            )
            from opentelemetry.sdk.trace.sampling import ALWAYS_ON

            self.provider = TracerProvider(shutdown_on_exit=False, sampler=ALWAYS_ON)
            self.sink = InMemorySpanExporter()
            self.provider.add_span_processor(SimpleSpanProcessor(self.sink))
            self.tracer = FITracer(self.provider.get_tracer("orderguard"))

    @contextmanager
    def step(self, name, kind="tool"):
        start = perf_counter_ns()
        info = {}
        if self.provider:
            with self.tracer.start_as_current_span(name, fi_span_kind=kind) as span:
                yield info
                for k, v in info.items():
                    span.set_attribute("orderguard." + k, v)
        else:
            yield info
        self.steps.append(
            dict(name=name, ms=round((perf_counter_ns() - start) / 1e6, 3), detail=info)
        )

    def finish(self):
        if self.provider:
            for span in self.sink.get_finished_spans():
                self.records.append(
                    dict(
                        trace=format(span.context.trace_id, "032x"),
                        span=format(span.context.span_id, "016x"),
                        parent=format(span.parent.span_id, "016x")
                        if span.parent
                        else None,
                        name=span.name,
                        ms=round((span.end_time - span.start_time) / 1e6, 3),
                        attributes=dict(span.attributes),
                    )
                )
            self.provider.shutdown()
        return self.steps


def trace_installed():
    from importlib.util import find_spec

    return find_spec("fi_instrumentation") is not None
