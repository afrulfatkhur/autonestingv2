import sys, os, unittest
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','src'))
from nesting import Piece,RaglanNestingEngine,NestingError
from corel_bridge import CorelBridge
from shapely.geometry import Polygon

class NestingTests(unittest.TestCase):
    # Coordinates are expressed in centimetres (cm), matching app input.
    def setUp(self):
        self.pieces=[Piece('front','front',[(0,0),(100,0),(100,150),(0,150)]),
                     Piece('back','back',[(0,0),(100,0),(100,150),(0,150)]),
                     Piece('sleeveL','sleeve',[(0,0),(80,20),(60,80),(10,70)]),
                     Piece('sleeveR','sleeve',[(0,0),(80,20),(60,80),(10,70)])]
    def test_places_contours_without_overlap(self):
        engine=RaglanNestingEngine(500,500,margin=5,gap=4,step=5)
        placements=engine.nest(self.pieces)
        self.assertEqual(len(placements),4)
        shapes=[Polygon(p.points) for p in placements]
        for i,a in enumerate(shapes):
            self.assertTrue(a.is_valid)
            for b in shapes[i+1:]: self.assertFalse(a.intersects(b))
        for shape in shapes:
            self.assertGreaterEqual(shape.bounds[0],5)
            self.assertGreaterEqual(shape.bounds[1],5)
            self.assertLessEqual(shape.bounds[2],495)
            self.assertLessEqual(shape.bounds[3],495)
    def test_quantity_expands(self):
        p=Piece('panel','front',[(0,0),(30,0),(30,40),(0,40)],quantity=3)
        self.assertEqual(len(RaglanNestingEngine(200,200,step=5).nest([p])),3)
    def test_reject_invalid_count(self):
        with self.assertRaises(NestingError): RaglanNestingEngine(100,100).nest([Piece('x','x',[(0,0),(1,0),(0,1)],0)])
    def test_piece_too_large(self):
        with self.assertRaises(NestingError): RaglanNestingEngine(50,50).nest([Piece('x','x',[(0,0),(100,0),(100,100),(0,100)])])

if __name__=='__main__': unittest.main()
