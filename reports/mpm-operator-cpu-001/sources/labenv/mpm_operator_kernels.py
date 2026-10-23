"""Manufactured geometry annotation for an MPM operator-only diagnostic."""
import warp.fem as fem


@fem.integrand
def geometry_environment(s:fem.Sample,domain:fem.Domain):
    return float(fem.environment_index(domain,s))
