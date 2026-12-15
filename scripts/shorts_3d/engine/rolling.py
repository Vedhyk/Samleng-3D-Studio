"""Lossless rolling of a uniform solid sphere on a sampled centre path in metres."""
from bisect import bisect_right
from math import hypot, sqrt


class RollingPath:
    def __init__(self, points, gravity=9.81):
        self.points = list(points)
        if len(self.points) < 2 or gravity <= 0:
            raise ValueError('Need a track and positive gravity')
        self.times, self.lengths, self.speeds = [0.], [0.], [0.]
        start = self.points[0][1]
        for (x,z),(u,h) in zip(self.points,self.points[1:]):
            ds = hypot(u-x,h-z)
            if ds == 0 or h > start:
                raise ValueError('Degenerate or unreachable segment')
            # mgh = mv²/2 + (2mr²/5)(v/r)²/2
            speed = sqrt(10*gravity*(start-h)/7)
            if self.speeds[-1]+speed == 0:
                raise ValueError('Cannot coast from rest')
            dt = 2*ds/(self.speeds[-1]+speed)
            self.times.append(self.times[-1]+dt)
            self.lengths.append(self.lengths[-1]+ds)
            self.speeds.append(speed)
        self.finish = self.times[-1]

    def sample(self, seconds):
        """x, z, arc length and speed. Clamp outside the recorded race interval."""
        t = max(0.,min(self.finish,seconds))
        i = min(len(self.times)-2,bisect_right(self.times,t)-1)
        dt = t-self.times[i]
        u = dt/(self.times[i+1]-self.times[i])
        v = self.speeds[i]+u*(self.speeds[i+1]-self.speeds[i])
        ds = dt*(self.speeds[i]+v)/2
        a = ds/(self.lengths[i+1]-self.lengths[i])
        x,z = self.points[i]
        dx,dz = self.points[i+1]
        return x+a*(dx-x), z+a*(dz-z), self.lengths[i]+ds, v
