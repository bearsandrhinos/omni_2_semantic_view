#!/usr/bin/env python3
"""
Demo script showing how to use the Omni to Semantic Views Generator components programmatically.
This script demonstrates the core functionality without requiring a Streamlit interface.
"""

import sys
import os

# Add the current directory to the path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def demo_semantic_view_generation():
    """Demonstrate semantic view generation with sample data."""
    print("🔗 Omni to Semantic Views Generator Demo")
    print("=" * 50)
    
    # Define the SnowflakeSemanticView class directly for demo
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
    
    # Create a sample semantic view for a sales topic
    print("\n📊 Creating a sample 'Sales' semantic view...")
    
    sv = SnowflakeSemanticView("Sales")
    
    # Add tables
    sv.add_table("orders", "sales_db.public.orders", "order_id", comment="Customer orders")
    sv.add_table("customers", "sales_db.public.customers", "customer_id", comment="Customer information")
    sv.add_table("products", "sales_db.public.products", "product_id", comment="Product catalog")
    
    # Add relationships
    sv.add_relationship("orders_customers", "orders", "customer_id", "customers")
    sv.add_relationship("orders_products", "orders", "product_id", "products")
    
    # Add dimensions
    sv.add_dimension("order_date", '"order_date"', comment="Date when order was placed")
    sv.add_dimension("customer_name", '"customer_name"', comment="Customer full name")
    sv.add_dimension("product_name", '"product_name"', comment="Product name")
    sv.add_dimension("product_category", '"product_category"', comment="Product category")
    
    # Add metrics
    sv.add_metric("total_sales", "SUM(order_amount)", comment="Total sales amount")
    sv.add_metric("order_count", "COUNT(*)", comment="Number of orders")
    sv.add_metric("avg_order_value", "AVG(order_amount)", comment="Average order value")
    sv.add_metric("unique_customers", "COUNT(DISTINCT customer_id)", comment="Number of unique customers")
    
    # Generate SQL
    sql = sv.generate_sql()
    
    print("\n📝 Generated Snowflake Semantic View SQL:")
    print("-" * 50)
    print(sql)
    
    return sv

def demo_topic_processing():
    """Demonstrate topic processing with sample data."""
    print("\n\n📋 Topic Processing Demo")
    print("=" * 30)
    
    # Import the Topic model
    from models.topic import Topic, View, Dimension, Measure, Relationship, PrimaryKey, OnClause, Operand
    
    # Create sample topic data
    print("Creating sample topic data...")
    
    # Create dimensions
    dim1 = Dimension(
        field_name="order_date",
        fully_qualified_field_name="orders.order_date",
        description="Order date"
    )
    
    dim2 = Dimension(
        field_name="customer_name",
        fully_qualified_field_name="customers.customer_name",
        description="Customer name"
    )
    
    # Create measures
    meas1 = Measure(
        field_name="order_amount",
        fully_qualified_field_name="orders.order_amount",
        description="Order amount"
    )
    
    meas2 = Measure(
        field_name="order_count",
        fully_qualified_field_name="orders.order_count",
        description="Order count"
    )
    
    # Create primary keys
    pk1 = PrimaryKey(field_name="order_id")
    pk2 = PrimaryKey(field_name="customer_id")
    
    # Create views
    orders_view = View(
        name="orders",
        fully_scoped_table_name="sales_db.public.orders",
        primary_key=[pk1],
        dimensions=[dim1],
        measures=[meas1, meas2]
    )
    
    customers_view = View(
        name="customers",
        fully_scoped_table_name="sales_db.public.customers",
        primary_key=[pk2],
        dimensions=[dim2],
        measures=[]
    )
    
    # Create relationships
    operand = Operand(field_name="customer_id")
    on_clause = OnClause(operands=[operand])
    
    relationship = Relationship(
        id="orders_customers",
        left_view_name="orders",
        right_view_name="customers",
        on=on_clause
    )
    
    # Create topic
    topic = Topic(
        name="Sales",
        views=[orders_view, customers_view],
        relationships=[relationship]
    )
    
    print(f"✅ Created topic: {topic.name}")
    print(f"   - Views: {len(topic.views)}")
    print(f"   - Relationships: {len(topic.relationships)}")
    
    # Show view details
    for i, view in enumerate(topic.views, 1):
        print(f"   View {i}: {view.name}")
        print(f"     - Table: {view.fully_scoped_table_name}")
        print(f"     - Dimensions: {len(view.dimensions)}")
        print(f"     - Measures: {len(view.measures)}")
    
    return topic

def demo_utility_functions():
    """Demonstrate utility functions."""
    print("\n\n🔧 Utility Functions Demo")
    print("=" * 30)
    
    # Define utility functions directly
    def remove_braces(s: str) -> str:
        return s.replace("${", "").replace("}", "")
    
    def transform_sql(s: str) -> str:
        return remove_braces(s)
    
    # Test cases
    test_cases = [
        "${field_name}",
        "${table.column}",
        "SELECT ${field} FROM ${table}",
        "no_braces_here",
        "${complex.expression.with.dots}"
    ]
    
    print("Testing brace removal and SQL transformation:")
    for test_case in test_cases:
        result = remove_braces(test_case)
        print(f"  '{test_case}' -> '{result}'")
    
    return True

def main():
    """Run the complete demo."""
    try:
        # Run all demos
        demo_semantic_view_generation()
        demo_topic_processing()
        demo_utility_functions()
        
        print("\n\n🎉 Demo completed successfully!")
        print("\nTo use the full application:")
        print("1. Run: python -m streamlit run omni_semantic_view_app.py")
        print("2. Open your browser to the provided URL")
        print("3. Enter your Omni credentials and topic information")
        print("4. Select the components you want in your semantic view")
        print("5. Generate the SQL and copy it to Snowflake")
        
    except Exception as e:
        print(f"\n❌ Demo failed with error: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main()) 