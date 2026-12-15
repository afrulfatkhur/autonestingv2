import os
import sys
import unittest

sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','src'))
from corel_bridge import CorelBridge


class Collection:
    def __init__(self,items):
        self.items=items
        self.Count=len(items)
    def Item(self,index):
        return self.items[index-1]


class Node:
    def __init__(self,x,y):
        self.PositionX=x
        self.PositionY=y


class Curve:
    def __init__(self,points,closed=True):
        self.Closed=closed
        self.Nodes=Collection([Node(x,y) for x,y in points])


class Shape:
    def __init__(self,shape_type,curve=None,children=None):
        self.Type=shape_type
        self.Curve=curve
        if children is not None:
            self.Shapes=Collection(children)


class Document:
    Unit='inch'


class CorelGroupCaptureTests(unittest.TestCase):
    def test_reads_nested_group_curves_and_ignores_size_text(self):
        outline=Shape(3,Curve([(10,20),(14,20),(14,26),(10,26)]))
        size_label=Shape(6)
        nested_group=Shape(7,children=[outline,size_label])
        selected_group=Shape(7,children=[nested_group])
        bridge=CorelBridge()
        bridge.app=type('App',(),{'ActiveDocument':Document()})()

        contours=bridge._read_selected_curves(Collection([selected_group]))

        self.assertEqual(len(contours),1)
        self.assertEqual(contours[0]['points'],[(0.0,0.0),(4.0,0.0),(4.0,6.0),(0.0,6.0)])
        self.assertEqual(bridge.app.ActiveDocument.Unit,'inch')

    def test_ignores_open_curves(self):
        open_outline=Shape(3,Curve([(0,0),(2,0),(2,2)],closed=False))
        bridge=CorelBridge()
        bridge.app=type('App',(),{'ActiveDocument':Document()})()

        with self.assertRaisesRegex(RuntimeError,'kurva tertutup'):
            bridge._read_selected_curves(Collection([open_outline]))


if __name__=='__main__':
    unittest.main()
