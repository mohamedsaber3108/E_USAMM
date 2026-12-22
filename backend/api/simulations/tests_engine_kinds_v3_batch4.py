"""
Tests for P25-F additional simulation kinds.

Item: F (P25 remaining sim kinds: decision_tree, resource_allocation, negotiation)
"""
from django.test import TestCase, override_settings

from .engine.kinds.registry import available_kinds, get_kind, KindError


class DecisionTreeKindTest(TestCase):
    """Test decision_tree kind."""
    
    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_decision_tree_available(self):
        """decision_tree is in available kinds when flag is on."""
        self.assertIn('decision_tree', available_kinds())
    
    @override_settings(SIM_V3_KINDS_ENABLED=False)
    def test_decision_tree_gated(self):
        """decision_tree is not available when flag is off."""
        self.assertNotIn('decision_tree', available_kinds())
    
    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_decision_tree_world_creation(self):
        """Can create a decision_tree world."""
        cls = get_kind('decision_tree')
        self.assertEqual(cls.KIND, 'decision_tree')
    
    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_decision_tree_step(self):
        """Can step through a decision tree."""
        cls = get_kind('decision_tree')
        spec = {
            'kind': 'decision_tree',
            'nodes': [
                {'id': 'start', 'text': 'Start', 'choices': [{'text': 'A', 'next': 'end'}]},
                {'id': 'end', 'text': 'End', 'score': 10},
            ],
            'start_node': 'start',
        }
        world = cls.from_spec(spec, seed=42)
        result = world.step({'choice': 0})
        self.assertIn('done', result)


class ResourceAllocationKindTest(TestCase):
    """Test resource_allocation kind."""
    
    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_resource_allocation_available(self):
        """resource_allocation is in available kinds when flag is on."""
        self.assertIn('resource_allocation', available_kinds())
    
    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_resource_allocation_world_creation(self):
        """Can create a resource_allocation world."""
        cls = get_kind('resource_allocation')
        self.assertEqual(cls.KIND, 'resource_allocation')
    
    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_resource_allocation_step(self):
        """Can make allocations."""
        cls = get_kind('resource_allocation')
        spec = {
            'kind': 'resource_allocation',
            'budget': 100,
            'categories': [
                {'id': 'cat1', 'name': 'Category 1', 'min': 0, 'max': 100, 'weight': 1.0},
            ],
        }
        world = cls.from_spec(spec, seed=42)
        result = world.step({'allocations': {'cat1': 50}})
        self.assertEqual(result['total_allocated'], 50)


class NegotiationKindTest(TestCase):
    """Test negotiation kind."""
    
    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_negotiation_available(self):
        """negotiation is in available kinds when flag is on."""
        self.assertIn('negotiation', available_kinds())
    
    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_negotiation_world_creation(self):
        """Can create a negotiation world."""
        cls = get_kind('negotiation')
        self.assertEqual(cls.KIND, 'negotiation')
    
    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_negotiation_accept(self):
        """Can accept an offer."""
        cls = get_kind('negotiation')
        spec = {
            'kind': 'negotiation',
            'initial_offer': {'salary': 50000},
            'targets': {'min_salary': 45000, 'target_salary': 60000},
        }
        world = cls.from_spec(spec, seed=42)
        result = world.step({'action': 'accept'})
        self.assertTrue(result['done'])
        self.assertIsNotNone(result['agreement'])


class AvailableKindsCountTest(TestCase):
    """Test total available kinds count."""
    
    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_total_kinds_count(self):
        """Should have at least 13 kinds (10 original + 3 new)."""
        kinds = available_kinds()
        self.assertGreaterEqual(len(kinds), 13)
        
        # Check new kinds are present
        self.assertIn('decision_tree', kinds)
        self.assertIn('resource_allocation', kinds)
        self.assertIn('negotiation', kinds)
        
        # Check original kinds still present
        self.assertIn('stocks_flows', kinds)
        self.assertIn('queue_ops', kinds)
        self.assertIn('stakeholder_roleplay', kinds)
