"""CPU reference dynamics and method-independent synthetic development worlds.

This is NOT the planned VMAS/Gazebo fidelity implementation.
"""
from dataclasses import dataclass, field
import math
import random
from .schema import Task, digest


def keyed_rng(*parts):
    return random.Random(int(digest(parts)[:16], 16))


@dataclass
class Body:
    id: str
    x: float
    y: float
    heading: float = 0.0
    speed: float = 0.0
    energy: float = 100.0
    alive: bool = True
    target: tuple | None = None
    last_sample: float = -1.0


@dataclass
class World:
    seed: int
    bodies: list[Body]
    tasks: list[Task]
    horizon: float = 180.0
    dt: float = .1
    gateways: dict = field(default_factory=lambda: {'g0': (5., 20.), 'g1': (35., 20.)})
    obstacles: tuple = ((18., 8., 22., 14.), (18., 26., 22., 32.))
    partition: tuple | None = None  # start, end, x cut
    loss: float = .03
    delay: tuple = (.1, 2.0)
    bias: dict = field(default_factory=dict)  # sensor -> (start,end,bias)
    host_failure: tuple | None = None

    def truth(self, x, y, t):
        return .4 + .15 * math.sin(x / 9 + t / 60) + .1 * math.cos(y / 8 - t / 45)

    def free(self, x, y, radius=.25):
        return (radius <= x <= 40-radius and radius <= y <= 40-radius and
                not any(a-radius <= x <= c+radius and b-radius <= y <= d+radius
                        for a,b,c,d in self.obstacles))

    def line_of_sight(self, a, b):
        # Conservative exact slab intersection against rectangular obstacles.
        dx, dy = b[0]-a[0], b[1]-a[1]
        for x0,y0,x1,y1 in self.obstacles:
            low, high = 0., 1.
            for origin, delta, lo, hi in [(a[0],dx,x0,x1),(a[1],dy,y0,y1)]:
                if abs(delta) < 1e-12:
                    if not lo <= origin <= hi:
                        low, high = 1., 0.
                        break
                else:
                    u,v = sorted(((lo-origin)/delta,(hi-origin)/delta))
                    low,high = max(low,u),min(high,v)
            if low <= high:
                return False
        return True

    def linked(self, a, b, now):
        if math.dist(a,b) > 12 or not self.line_of_sight(a,b):
            return False
        if self.partition and self.partition[0] <= now < self.partition[1]:
            cut = self.partition[2]
            if (a[0] < cut) != (b[0] < cut):
                return False
        return True

    def physics(self):
        events = []
        # Stable host-ID order is a common actuator/collision tie rule.
        for body in sorted(self.bodies,key=lambda b:b.id):
            if not body.alive:
                continue
            body.energy = max(0.,body.energy-.05*self.dt)
            if body.target is None or body.energy <= 0:
                body.speed=max(0.,body.speed-.25*self.dt)
                continue
            dx,dy=body.target[0]-body.x,body.target[1]-body.y
            distance=math.hypot(dx,dy)
            desired=math.atan2(dy,dx)
            delta=(desired-body.heading+math.pi)%(2*math.pi)-math.pi
            body.heading+=max(-self.dt,min(self.dt,delta))
            desired_speed=min(.5,distance/self.dt)*max(0.,math.cos(delta))
            body.speed+=max(-.25*self.dt,min(.25*self.dt,desired_speed-body.speed))
            nx=body.x+body.speed*self.dt*math.cos(body.heading)
            ny=body.y+body.speed*self.dt*math.sin(body.heading)
            collision=not self.free(nx,ny) or any(other.id!=body.id and other.alive and math.dist((nx,ny),(other.x,other.y))<.5-1e-9 for other in self.bodies)
            if collision:
                body.speed=0.
                events.append({'kind':'collision_prevented','host':body.id})
            else:
                body.energy=max(0.,body.energy-.2*math.dist((nx,ny),(body.x,body.y)))
                body.x,body.y=nx,ny
            if distance<.2:
                body.target=None
        return events


def development_world(seed=0, bodies=8, regime='healthy', horizon=180.):
    if bodies not in (4,8,16,24):
        raise ValueError('development body count must be 4,8,16,24')
    rng=keyed_rng('PILOT_REFERENCE_V1',seed)
    hosts=[Body(f'h{i}', 4.+(i%4)*9., 17.+(i//4)*1.) for i in range(bodies)]
    tasks=[]
    for i in range(16):
        release=float(rng.randint(0,min(90,max(0,int(horizon)-45))))
        deadline=min(horizon,release+rng.randint(45,90))
        x,y=rng.choice([(8.,18.),(13.,22.),(26.,18.),(32.,22.)])
        tasks.append(Task(f't{i}',release,deadline,x,y,1+i%2,1+2*(i%3==0),gateway='g0' if x<20 else 'g1'))
    w=World(seed,hosts,tasks,horizon=horizon)
    if regime in ('partition','mixed'):
        w.partition=(70.,110.,20.)
    if regime in ('sensor','mixed'):
        w.bias={'s1':(60.,150.,.15)}
    if regime in ('host','mixed'):
        w.host_failure=(90.,'h2')
    if regime not in ('healthy','partition','sensor','host','mixed'):
        raise ValueError('unknown development regime')
    return w
