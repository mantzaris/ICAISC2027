"""Analytic and geometry checks for the common CPU motion reference.

These do not substitute for the planned independent VMAS/Gazebo comparison.
"""
import math
import random
import unittest

from gprme.world import Body, World


class WorldDynamicsTests(unittest.TestCase):
    def world(self, body, **kwargs):
        return World(1, [body], [], obstacles=kwargs.pop('obstacles', ()), **kwargs)

    def test_uncommanded_braking_integrates_analytic_stopping_distance(self):
        body = Body('h0', 5, 20, speed=.5)
        world = self.world(body)
        for _ in range(30):
            previous = body.speed
            self.assertEqual(world.physics(), [])
            self.assertLessEqual(previous-body.speed, .25*world.dt+1e-12)
        self.assertAlmostEqual(body.x, 5+.5**2/(2*.25), places=12)
        self.assertAlmostEqual(body.speed, 0, places=12)
        self.assertAlmostEqual(body.energy, 100-.05*3-.2*.5, places=10)

    def test_partial_tick_braking_does_not_add_fictitious_displacement(self):
        body = Body('h0', 5, 20, speed=.01)
        world = self.world(body)
        world.physics()
        self.assertEqual(body.speed, 0)
        self.assertAlmostEqual(body.x, 5+.01**2/(2*.25), places=12)

    def test_depleted_energy_uses_passive_braking(self):
        body = Body('h0', 5, 20, speed=.5, energy=0, target=(10, 20))
        world = self.world(body)
        for _ in range(25):
            world.physics()
        self.assertAlmostEqual(body.x, 5.5, places=12)
        self.assertEqual(body.energy, 0)
        self.assertAlmostEqual(body.speed, 0, places=12)

    def test_acceleration_turning_and_arrival(self):
        body = Body('h0', 5, 20, heading=math.pi/2, target=(10, 20))
        world = self.world(body)
        for _ in range(300):
            speed, heading = body.speed, body.heading
            self.assertEqual(world.physics(), [])
            self.assertLessEqual(abs(body.speed-speed), .25*world.dt+1e-12)
            self.assertLessEqual(abs(body.heading-heading), world.dt+1e-12)
            self.assertLessEqual(body.speed, .5)
        self.assertIsNone(body.target)
        self.assertLess(math.dist((body.x, body.y), (10, 20)), .09)
        self.assertAlmostEqual(body.speed, 0, places=12)

    def test_shared_rest_tolerance_turns_residual_but_brakes_real_coasting(self):
        for speed,turns in ((1e-7,True),(.01,False)):
            body=Body('h0',5,20,heading=math.pi/2,speed=speed,target=(10,20))
            world=self.world(body);start=(body.x,body.y);heading=body.heading
            command=world.drive_command(body)
            self.assertEqual((body.x,body.y),start)
            self.assertEqual(body.heading!=heading,turns)
            self.assertLessEqual(abs(command.yaw_rate),1+1e-12)
            self.assertLessEqual(abs(command.endpoint_speed-speed),.25*world.dt+1e-12)
            self.assertEqual(command.endpoint_speed,0)
            self.assertGreaterEqual(command.distance,0)
            self.assertAlmostEqual(command.distance,speed*speed/(2*.25),places=12)

    def test_static_route_reaches_goal_without_crossing_inflated_obstacle(self):
        body = Body('h0', 5, 10, target=(35, 10))
        world = self.world(body, obstacles=((18., 8., 22., 14.),))
        route = world.route_to((5, 10), (35, 10))
        self.assertGreater(len(route), 1)
        previous = (5, 10)
        for waypoint in route:
            self.assertTrue(world.traversable_segment(previous, waypoint))
            previous = waypoint
        for _ in range(1000):
            old_position, old_speed = (body.x, body.y), body.speed
            events = world.physics()
            self.assertEqual(events, [])
            self.assertTrue(world.traversable_segment(old_position, (body.x, body.y)))
            self.assertLessEqual(abs(body.speed-old_speed), .25*world.dt+1e-12)
        self.assertLess(math.dist((body.x, body.y), (35, 10)), .09)
        self.assertIsNone(body.target)

    def test_seeded_obstacle_routes_have_no_corner_cutting(self):
        # Diverse bearings reveal accumulated heading error and stopping short
        # of tight corners; these are development geometry fixtures only.
        rng = random.Random(431)
        for case in range(100):
            world = World(case, [], [])
            points = []
            while len(points) < 2:
                point = (rng.uniform(1, 39), rng.uniform(1, 39))
                if world.free(*point):
                    points.append(point)
            body = Body('h0', *points[0], heading=rng.uniform(-math.pi, math.pi), target=points[1])
            world.bodies = [body]
            with self.subTest(case=case):
                for _ in range(1800):
                    self.assertEqual(world.physics(), [])
                self.assertLess(math.dist((body.x, body.y), points[1]), .02)

    def test_new_target_invalidates_old_route_without_teleporting(self):
        body = Body('h0', 5, 10, target=(35, 10))
        world = self.world(body, obstacles=((18., 8., 22., 14.),))
        for _ in range(30):
            world.physics()
        body.target = (5, 20)
        for _ in range(600):
            previous = (body.x, body.y)
            world.physics()
            self.assertLessEqual(math.dist(previous, (body.x, body.y)), .5*world.dt+1e-12)
        self.assertLess(math.dist((body.x, body.y), (5, 20)), .09)

    def test_blocked_goal_returns_no_route(self):
        world = self.world(Body('h0', 5, 10), obstacles=((18., 8., 22., 14.),))
        self.assertIsNone(world.route_to((5, 10), (20, 10)))
        self.assertIsNone(world.route_to((5, 10), (41, 10)))
        # A wall touching both boundaries divides the traversable domain.
        world.obstacles = ((19., 0., 21., 40.),)
        self.assertIsNone(world.route_to((5, 10), (35, 10)))

    def test_stationary_neighbor_braking_avoids_collision_projection(self):
        moving = Body('h0', 5, 20, target=(10, 20))
        fixed = Body('h1', 7, 20, energy=0)
        world = World(1, [moving, fixed], [], obstacles=())
        for _ in range(300):
            self.assertEqual(world.physics(), [])
            self.assertGreaterEqual(math.dist((moving.x, moving.y), (fixed.x, fixed.y)), .5)
        self.assertAlmostEqual(moving.speed, 0, places=10)

    def test_sudden_obstruction_has_explicit_exceptional_safety_projection(self):
        moving = Body('h0', 5, 20, speed=.5)
        world = self.world(moving)
        # Obstruction is introduced inside the existing stopping distance.
        world.obstacles = ((5.29, 19., 6., 21.),)
        events = world.physics()
        self.assertEqual(moving.x, 5)
        self.assertEqual(moving.speed, 0)
        self.assertEqual(events[0]['kind'], 'collision_prevented')
        self.assertTrue(events[0]['safety_projection'])
        self.assertGreater(events[0]['implied_deceleration'], .25)


if __name__ == '__main__':
    unittest.main()
