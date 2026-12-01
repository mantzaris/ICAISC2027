"""CPU reference dynamics and method-independent synthetic development worlds.

This is NOT the planned VMAS/Gazebo fidelity implementation.
"""
from dataclasses import dataclass, field
import math
import heapq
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
    # Private low-level navigation state; every controller uses the same service.
    route: list = field(default_factory=list, repr=False)
    navigation_target: tuple | None = field(default=None, repr=False)


@dataclass(frozen=True)
class DriveCommand:
    """Shared navigation/drive intent, independent of pose integration."""
    host: str
    old_speed: float
    endpoint_speed: float
    old_heading: float
    endpoint_heading: float
    midpoint_speed: float
    distance: float
    yaw_rate: float
    events: tuple


@dataclass
class World:
    seed: int
    bodies: list[Body]
    tasks: list[Task]
    horizon: float = 180.0
    dt: float = .1
    stopped_speed_tolerance: float = .001  # common1mm/s rest tolerance; never clamp native state
    gateways: dict = field(default_factory=lambda: {'g0': (5., 20.), 'g1': (35., 20.)})
    obstacles: tuple = ((18., 8., 22., 14.), (18., 26., 22., 32.))
    partition: tuple | None = None  # start, end, x cut
    additional_cuts: list = field(default_factory=list)  # registered probe overlays; preserve ordinary fault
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

    @staticmethod
    def _segment_hits_rect(start, end, rect):
        low, high = 0., 1.
        for origin, destination, lo, hi in zip(start, end, rect[:2], rect[2:]):
            delta = destination-origin
            if abs(delta) < 1e-12:
                if not lo <= origin <= hi:
                    return False
            else:
                u, v = sorted(((lo-origin)/delta, (hi-origin)/delta))
                low, high = max(low, u), min(high, v)
        return low <= high

    def line_of_sight(self, a, b):
        return not any(self._segment_hits_rect(a, b, rect) for rect in self.obstacles)

    def traversable_segment(self, a, b, radius=.25):
        """Swept circular footprint, conservatively using inflated rectangles."""
        return (self.free(*a, radius=radius) and self.free(*b, radius=radius)
                and not any(self._segment_hits_rect(a, b,
                    (x0-radius, y0-radius, x1+radius, y1+radius))
                    for x0, y0, x1, y1 in self.obstacles))

    def route_to(self, start, goal):
        """Deterministic shortest visibility-graph path on the common static map.

        Only public geometry is used; no tasks, hidden field or peer memory.
        Returns waypoints excluding start, or None for an inaccessible endpoint.
        Dynamic hosts use local braking below, not privileged global replanning.
        """
        start, goal = tuple(start), tuple(goal)
        if not self.free(*start) or not self.free(*goal):
            return None
        if self.traversable_segment(start, goal):
            return [goal]
        clearance = .30  # 0.25 m body radius plus 0.05 m corner clearance.
        corners = set()
        for x0, y0, x1, y1 in self.obstacles:
            for x in (x0-clearance, x1+clearance):
                for y in (y0-clearance, y1+clearance):
                    if self.free(x, y):
                        corners.add((x, y))
        nodes = [start, goal] + sorted(corners - {start, goal})
        distances, previous = {0: 0.}, {}
        queue = [(0., 0)]
        while queue:
            distance, i = heapq.heappop(queue)
            if distance > distances[i] + 1e-12:
                continue
            if i == 1:
                path = [goal]
                while previous[i] != 0:
                    i = previous[i]
                    path.append(nodes[i])
                return list(reversed(path))
            for j, point in enumerate(nodes):
                if i == j or not self.traversable_segment(nodes[i], point):
                    continue
                candidate = distance + math.dist(nodes[i], point)
                if candidate < distances.get(j, math.inf) - 1e-12:
                    distances[j], previous[j] = candidate, i
                    heapq.heappush(queue, (candidate, j))
        return None

    @staticmethod
    def _point_segment_distance(point, start, end):
        dx, dy = end[0]-start[0], end[1]-start[1]
        norm = dx*dx+dy*dy
        t = 0. if norm == 0 else max(0., min(1.,
            ((point[0]-start[0])*dx+(point[1]-start[1])*dy)/norm))
        return math.hypot(point[0]-start[0]-t*dx, point[1]-start[1]-t*dy)

    def _safe_speed(self, speed, distance):
        # Reserve both this tick's trapezoidal travel and subsequent braking.
        # A changed target can be inside the current stopping distance; bounded
        # deceleration takes precedence there, and the body physically coasts.
        acceleration = .25
        radicand = (acceleration*self.dt/2)**2 + 2*acceleration*max(0., distance) - acceleration*self.dt*speed
        return max(0., math.sqrt(max(0., radicand))-acceleration*self.dt/2)

    def linked(self, a, b, now):
        if math.dist(a,b) > 12 or not self.line_of_sight(a,b):
            return False
        for start, end, cut in ([self.partition] if self.partition else []) + self.additional_cuts:
            if start <= now < end and (a[0] < cut) != (b[0] < cut):
                return False
        return True

    def drive_command(self, body):
        """Common controller without pose integration or collision projection.

        Mutates navigation, commanded endpoint speed/heading and idle energy;
        never changes x/y. Call once per tick for each live body. Native adapters
        may realize the endpoint command independently and replace speed/heading
        with measured native state. Midpoint speed/distance reproduce the CPU
        reference's exact acceleration/braking integral, including partial stops.
        """
        if not math.isfinite(self.dt) or self.dt <= 0:
            raise ValueError('physics dt must be finite and positive')
        if not math.isfinite(self.stopped_speed_tolerance) or not 0<=self.stopped_speed_tolerance<=.025:
            raise ValueError('invalid common stopped-speed tolerance')
        if not body.alive:
            return None
        old_heading=body.heading
        events=[]
        body.energy = max(0., body.energy-.05*self.dt)
        if body.target != body.navigation_target:
            body.navigation_target = body.target
            body.route = [] if body.target is None else self.route_to((body.x, body.y), body.target)
            if body.route is None:
                events.append({'kind': 'navigation_unreachable', 'host': body.id,
                               'target': body.target})
                body.target = body.navigation_target = None
                body.route = []
        desired_speed = 0.
        if body.route and body.energy > 0:
            waypoint = body.route[0]
            distance = math.dist((body.x, body.y), waypoint)
            if distance <= .011 and body.speed <= .025 + 1e-12:
                body.route.pop(0)
                if not body.route:
                    body.target = body.navigation_target = None
                # Finish braking before the next corner's turn.
            else:
                desired = math.atan2(waypoint[1]-body.y, waypoint[0]-body.x)
                delta = (desired-body.heading+math.pi) % (2*math.pi)-math.pi
                if abs(delta) > .01:
                    if body.speed <= self.stopped_speed_tolerance:
                        body.heading += max(-self.dt, min(self.dt, delta))
                else:
                    # Track small angular residuals while driving; holding a
                    # 0.01 rad error over a long edge can cut into a corner.
                    body.heading += max(-self.dt, min(self.dt, delta))
                    desired_speed = min(.5, self._safe_speed(body.speed, distance-.01))
        # Nearby physical disks are visible to the common collision sensor.
        # Brake for disks intersecting the forward swept corridor. A contact
        # deadlock is possible; this is not a globally informed MAPF solver.
        ux, uy = math.cos(body.heading), math.sin(body.heading)
        for other in self.bodies:
            if other.id == body.id or not other.alive:
                continue
            dx, dy = other.x-body.x, other.y-body.y
            forward, lateral = dx*ux+dy*uy, abs(dx*uy-dy*ux)
            if forward > 0 and lateral < .5:
                clearance = forward-math.sqrt(.25-lateral*lateral)-.02
                desired_speed = min(desired_speed, self._safe_speed(body.speed, clearance))
        old_speed = body.speed
        body.speed = max(0., min(.5, old_speed + max(-.25*self.dt,
                          min(.25*self.dt, desired_speed-old_speed))))
        distance = (old_speed+body.speed)*self.dt/2
        if body.speed == 0 and old_speed < .25*self.dt:
            distance = old_speed*old_speed/(2*.25)
        return DriveCommand(body.id,old_speed,body.speed,old_heading,body.heading,
                            distance/self.dt,distance,(body.heading-old_heading)/self.dt,tuple(events))

    @staticmethod
    def settle_drive(body, traveled_distance):
        """Debit movement energy using realized distance, independently of pose."""
        if not math.isfinite(traveled_distance) or traveled_distance<0:
            raise ValueError('realized travel must be finite and nonnegative')
        body.energy = max(0., body.energy-.2*traveled_distance)

    def physics(self):
        """CPU pose integration of the shared controller, with explicit shielding.

        Preserve sorted sequential disk interaction from the original reference.
        Native physics adapters use drive_command, then their own integrator and
        contacts; they must not copy these CPU-computed endpoint positions.
        """
        if not math.isfinite(self.dt) or self.dt <= 0:
            raise ValueError('physics dt must be finite and positive')
        events=[]
        for body in sorted(self.bodies,key=lambda b:b.id):
            command=self.drive_command(body)
            if command is None: continue
            events.extend(command.events)
            distance=command.distance
            ux,uy=math.cos(body.heading),math.sin(body.heading)
            start=(body.x,body.y)
            end=(body.x+distance*ux,body.y+distance*uy)
            collision = (not self.traversable_segment(start, end) or any(
                other.id != body.id and other.alive and
                self._point_segment_distance((other.x, other.y), start, end) < .5-1e-9
                for other in self.bodies))
            if collision and distance > 0:
                body.speed = 0.
                events.append({'kind': 'collision_prevented', 'host': body.id,
                               'safety_projection': True, 'speed_before': command.old_speed,
                               'implied_deceleration': command.old_speed/self.dt})
            else:
                self.settle_drive(body,distance)
                body.x, body.y = end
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
