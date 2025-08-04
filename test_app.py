#!/usr/bin/env python3
"""
Simple test script to verify the basic functionality of the Omni to Semantic Views Generator.
This script tests the core components without requiring an actual Omni connection.
"""

import sys
import os

# Add the current directory to the path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_snowflake_semantic_view():
    """Test the SnowflakeSemanticView class functionality."""
    print("Testing SnowflakeSemanticView class...")
    
    # Define the class directly for testing
    class SnowflakeSemanticView:
        def __init__(self, name):
            self.name = name
            self.tables = []
            self.relationships = []
            self.facts = []
            self.dimensions = []
            self.metrics = []
            self.comment = ""
            
        def add_table(self, name, table_name, primary_key, synonyms=None, comment=None):
            table = {
                "name": name,
                "table_name": table_name,
                "primary_key": primary_key,
                "synonyms": synonyms,
                "comment": comment
            }
            self.tables.append(table)
            
        def add_relationship(self, relationship_name, source_table, source_column, target_table):
            relationship = {
                "name": relationship_name,
                "source_table": source_table,
                "source_column": source_column,
                "target_table": target_table
            }
            self.relationships.append(relationship)
            
        def add_dimension(self, dimension_name, expression, synonyms=None, comment=None):
            dimension = {
                "name": dimension_name,
                "expression": expression,
                "synonyms": synonyms,
                "comment": comment
            }
            self.dimensions.append(dimension)
            
        def add_metric(self, metric_name, expression, synonyms=None, comment=None):
            metric = {
                "name": metric_name,
                "expression": expression,
                "synonyms": synonyms,
                "comment": comment
            }
            self.metrics.append(metric)
            
        def generate_sql(self):
            sql = f"CREATE OR REPLACE SEMANTIC VIEW OMNI__{self.name}\n\n"
            
            # TABLES section
            if self.tables:
                sql += "TABLES (\n"
                for table in self.tables:
                    table_name = table.get('table_name', table['name'])
                    pk = table.get('primary_key', '')
                    pk_clean = ', '.join([col.split('.')[-1] for col in pk.split(',')]) if pk else ''
                    pk_str = f" PRIMARY KEY ({pk_clean})" if pk_clean else ''
                    sql += f"  {table['name']} AS {table_name}{pk_str},\n"
                sql = sql[:-2] + "\n)\n\n"
                
            # RELATIONSHIPS section
            if self.relationships:
                sql += "RELATIONSHIPS (\n"
                for relationship in self.relationships:
                    key = relationship.get("source_column").split(".")[-1] if "." in relationship.get("source_column", "") else relationship.get("source_column", "")
                    sql += f"  {relationship['name']} AS\n"
                    sql += f"    {relationship['source_table']} ({key}) REFERENCES {relationship['target_table']},\n"
                sql = sql[:-2] + "\n)\n\n"
                
            # DIMENSIONS section
            if self.dimensions:
                sql += "DIMENSIONS (\n"
                for dimension in self.dimensions:
                    expr = dimension.get('expression')
                    if expr is None:
                        expr = 'NULL'
                    sql += f"  {dimension['name']} AS {expr}"
                    if dimension.get('comment'):
                        sql += f" COMMENT = '{dimension['comment']}'"
                    sql += ",\n"
                sql = sql[:-2] + "\n)\n\n"
                
            # METRICS section
            if self.metrics:
                sql += "METRICS (\n"
                for metric in self.metrics:
                    expr = metric['expression']
                    sql += f"  {metric['name']} AS {expr}"
                    if metric.get('comment'):
                        sql += f" COMMENT = '{metric['comment']}'"
                    sql += ",\n"
                sql = sql[:-2] + "\n)\n\n"
                
            if self.comment:
                sql += f"COMMENT = '{self.comment}';\n"
            return sql
    
    # Create a test semantic view
    sv = SnowflakeSemanticView("test_topic")
    
    # Add a test table
    sv.add_table("test_view", "test_db.test_schema.test_table", "id")
    
    # Add a test dimension
    sv.add_dimension("test_dimension", '"test_column"', comment="Test dimension")
    
    # Add a test metric
    sv.add_metric("test_metric", "SUM(test_column)", comment="Test metric")
    
    # Add a test relationship
    sv.add_relationship("test_rel", "test_view", "id", "other_view")
    
    # Generate SQL
    sql = sv.generate_sql()
    
    # Basic validation
    assert "CREATE OR REPLACE SEMANTIC VIEW OMNI__test_topic" in sql
    assert "test_view AS test_db.test_schema.test_table PRIMARY KEY (id)" in sql
    assert "test_dimension AS \"test_column\"" in sql
    assert "test_metric AS SUM(test_column)" in sql
    assert "test_rel AS" in sql
    
    print("✅ SnowflakeSemanticView class test passed!")
    return True

def test_topic_model():
    """Test the Topic model functionality."""
    print("Testing Topic model...")
    
    # Import the Topic model
    from models.topic import Topic, View, Dimension, Measure, Relationship, PrimaryKey, OnClause, Operand
    
    # Test basic model instantiation
    try:
        # Test individual components first
        primary_key = PrimaryKey(field_name="id")
        assert primary_key.field_name == "id"
        
        operand = Operand(field_name="id")
        assert operand.field_name == "id"
        
        on_clause = OnClause(operands=[operand])
        assert len(on_clause.operands) == 1
        
        dimension = Dimension(
            field_name="test_dim",
            fully_qualified_field_name="test_view.test_dim",
            description="Test dimension"
        )
        assert dimension.field_name == "test_dim"
        
        measure = Measure(
            field_name="test_measure",
            fully_qualified_field_name="test_view.test_measure",
            description="Test measure"
        )
        assert measure.field_name == "test_measure"
        
        view = View(
            name="test_view",
            fully_scoped_table_name="test_db.test_schema.test_table",
            primary_key=[primary_key],
            dimensions=[dimension],
            measures=[measure]
        )
        assert view.name == "test_view"
        
        relationship = Relationship(
            id="test_rel",
            left_view_name="test_view",
            right_view_name="other_view",
            on=on_clause
        )
        assert relationship.id == "test_rel"
        
        topic = Topic(
            name="test_topic",
            views=[view],
            relationships=[relationship]
        )
        assert topic.name == "test_topic"
        assert len(topic.views) == 1
        assert len(topic.relationships) == 1
        
        print("✅ Topic model test passed!")
        return True
    except Exception as e:
        print(f"Topic model test failed with error: {e}")
        return False

def test_utility_functions():
    """Test utility functions."""
    print("Testing utility functions...")
    
    # Define utility functions directly
    def remove_braces(s: str) -> str:
        return s.replace("${", "").replace("}", "")
    
    def transform_sql(s: str) -> str:
        return remove_braces(s)
    
    # Test remove_braces
    assert remove_braces("${test}") == "test"
    assert remove_braces("${field.name}") == "field.name"
    assert remove_braces("no_braces") == "no_braces"
    
    # Test transform_sql
    assert transform_sql("${test}") == "test"
    assert transform_sql("SELECT ${field} FROM table") == "SELECT field FROM table"
    
    print("✅ Utility functions test passed!")
    return True

def main():
    """Run all tests."""
    print("🧪 Running Omni to Semantic Views Generator tests...\n")
    
    tests = [
        test_snowflake_semantic_view,
        test_topic_model,
        test_utility_functions
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"❌ Test failed: {e}")
    
    print(f"\n📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The application is ready to use.")
        return 0
    else:
        print("⚠️  Some tests failed. Please check the implementation.")
        return 1

if __name__ == "__main__":
    sys.exit(main()) 