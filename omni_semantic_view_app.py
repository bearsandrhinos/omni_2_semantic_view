import streamlit as st
import sys
from omni_python_sdk.api import OmniAPI
from models.topic import Topic
import requests
import traceback
import re

# --- Helper to fetch topic ---
def get_topic(client, model_id, topic_name):
    url = f"{client.base_url}/api/v1/models/{model_id}/topic/{topic_name}"
    response = requests.get(url, headers=client.headers)
    response.raise_for_status()
    return response.json()["topic"]

# --- Provided SDK logic (stubs for missing classes) ---
def remove_braces(s: str) -> str:
    return s.replace("${", "").replace("}", "")

def transform_sql(s: str) -> str:
    return remove_braces(s)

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
        print(f"[add_table] id(self)={id(self)} Appending:", table)
        self.tables.append(table)
        print("[add_table] self.tables now:", self.tables)
    def add_relationship(self, relationship_name, source_table, source_column, target_table):
        relationship = {
            "name": relationship_name,
            "source_table": source_table,
            "source_column": source_column,
            "target_table": target_table
        }
        self.relationships.append(relationship)
    def add_fact(self, fact_name, expression, comment=None):
        fact = {
            "name": fact_name,
            "expression": expression,
            "comment": comment
        }
        self.facts.append(fact)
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
    def set_comment(self, comment):
        self.comment = comment
    def generate_sql(self):
        sql = f"CREATE OR REPLACE SEMANTIC VIEW OMNI__{self.name}\n\n"
        # TABLES section
        if self.tables:
            sql += "TABLES (\n"
            for table in self.tables:
                # Use fully qualified table name and correct primary key(s)
                table_name = table.get('table_name', table['name'])
                # If table_name is not fully qualified, try to construct it
                if '.' not in table_name:
                    db = table.get('database')
                    schema = table.get('schema')
                    tname = table.get('table_name') or table['name']
                    if db and schema and tname:
                        table_name = f"{db}.{schema}.{tname}"
                    elif schema and tname:
                        table_name = f"{schema}.{tname}"
                # Primary key(s) should not be prefixed with view name
                pk = table.get('primary_key', '')
                # Remove view prefix if present
                pk_clean = ', '.join([col.split('.')[-1] for col in pk.split(',')]) if pk else ''
                pk_str = f" PRIMARY KEY ({pk_clean})" if pk_clean else ''
                sql += f"  {table['name']} AS {table_name}{pk_str},\n"
            sql = sql[:-2] + "\n)\n\n"
        # RELATIONSHIPS section (unchanged)
        if self.relationships:
            sql += "RELATIONSHIPS (\n"
            for relationship in self.relationships:
                key = relationship.get("source_column").split(".")[-1] if "." in relationship.get("source_column", "") else relationship.get("source_column", "")
                sql += f"  {relationship['name']} AS\n"
                sql += f"    {relationship['source_table']} ({key}) REFERENCES {relationship['target_table']},\n"
            sql = sql[:-2] + "\n)\n\n"
        # DIMENSIONS section (unchanged)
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
        # METRICS section (use aggregation expressions)
        if self.metrics:
            sql += "METRICS (\n"
            for metric in self.metrics:
                # For COUNT metrics, use COUNT(*) if field is 'count', 'id', or missing
                expr = metric['expression']
                if expr.startswith('COUNT('):
                    field = expr[6:-1].strip()
                    if field.lower() in ('count', 'id', '*', ''):
                        expr = 'COUNT(*)'
                    else:
                        expr = f"COUNT({field})"
                sql += f"  {metric['name']} AS {expr}"
                if metric.get('comment'):
                    sql += f" COMMENT = '{metric['comment']}'"
                sql += ",\n"
            sql = sql[:-2] + "\n)\n\n"
        if self.comment:
            sql += f"COMMENT = '{self.comment}';\n"
        return sql

def sematic_view_from_topic(topic, selected_dimensions, selected_measures, selected_relationships, selected_views):
    semantic_view = SnowflakeSemanticView(topic["name"] if isinstance(topic, dict) else topic.name)
    print(f"[sematic_view_from_topic] id(semantic_view) after instantiation: {id(semantic_view)}")
    views = topic["views"] if isinstance(topic, dict) else topic.views
    relationships = topic.get("relationships", []) if isinstance(topic, dict) else topic.relationships
    print("selected_views passed in:", selected_views)
    print("All view names:", [view['name'] if isinstance(view, dict) else view.name for view in views])
    for view in views:
        if (name := view["name"] if isinstance(view, dict) else view.name) not in selected_views:
            continue
        # Get fully qualified table name
        table_name = view.get("fully_scoped_table_name") if isinstance(view, dict) else getattr(view, "fully_scoped_table_name", None)
        # Get database/schema/table_name if available
        db = view.get("database") if isinstance(view, dict) else getattr(view, "database", None)
        schema = view.get("schema") if isinstance(view, dict) else getattr(view, "schema", None)
        tname = view.get("table_name") if isinstance(view, dict) else getattr(view, "table_name", None)
        # Get primary key(s)
        primary_key = view.get("primary_key") if isinstance(view, dict) else getattr(view, "primary_key", None)
        pk_str = ', '.join([k["field_name"] if isinstance(k, dict) else k.field_name for k in primary_key]) if primary_key and isinstance(primary_key, list) and primary_key else ''
        semantic_view.add_table(name, table_name=table_name or tname or name, primary_key=pk_str, synonyms=view.get("aliases") if isinstance(view, dict) else view.aliases, comment=view.get("description") if isinstance(view, dict) else view.description)
        # Also pass db and schema for fallback
        semantic_view.tables[-1]['database'] = db
        semantic_view.tables[-1]['schema'] = schema
        semantic_view.tables[-1]['table_name'] = tname
        print(f"Added table: {name} ({table_name or name})")
        print(f"[sematic_view_from_topic] id(semantic_view) after add_table: {id(semantic_view)}")
        # Only add selected dimensions/measures for this view
        dimensions = view["dimensions"] if isinstance(view, dict) else view.dimensions
        measures = view["measures"] if isinstance(view, dict) else view.measures
        for dimension in dimensions:
            print(f"    Dimension: {dimension}")
            if (dimension.get("date_type") if isinstance(dimension, dict) else dimension.date_type):
                continue
            if (fqfn := dimension.get("fully_qualified_name") if isinstance(dimension, dict) else getattr(dimension, "fully_qualified_name", None)) and fqfn in selected_dimensions:
                synonyms = dimension.get("synonyms") if isinstance(dimension, dict) else dimension.synonyms
                desc = dimension.get("description") if isinstance(dimension, dict) else dimension.description
                # Prefer dialect_sql, then sql, then field_name
                expr = None
                if isinstance(dimension, dict):
                    expr = dimension.get('dialect_sql') or dimension.get('sql')
                    if expr:
                        import re
                        expr = re.sub(r'\$\{([^}]+)\}', r'\1', expr)
                if not expr:
                    # Fallback to field name if no SQL expression found
                    field_name = dimension.get('field_name') if isinstance(dimension, dict) else getattr(dimension, 'field_name', None)
                    if field_name:
                        expr = field_name
                    else:
                        expr = 'NULL'
                
                # Determine the alias: use field_name for simple quoted columns, use expr for complex expressions
                field_name = dimension.get('field_name') if isinstance(dimension, dict) else getattr(dimension, 'field_name', None)
                if isinstance(expr, str) and expr.startswith('"') and expr.endswith('"') and len(expr) > 2:
                    # Simple quoted column like "ID" - use field_name as alias
                    alias = field_name
                else:
                    # Complex expression - use the expression as alias
                    alias = expr
                
                # Use fully qualified name as left, determined alias as right
                fully_scoped = dimension.get('fully_qualified_name') if isinstance(dimension, dict) else getattr(dimension, 'fully_qualified_name', None)
                semantic_view.add_dimension(fully_scoped, alias, synonyms=synonyms, comment=desc)
                print(f"Added dimension: {fully_scoped} AS {alias} to semantic_view id: {id(semantic_view)}")
        for measure in measures:
            if (fqfn := measure.get("fully_qualified_name") if isinstance(measure, dict) else getattr(measure, "fully_qualified_name", None)) and fqfn in selected_measures:
                # Build aggregation expression
                agg_type = measure.get("aggregate_type") if isinstance(measure, dict) else getattr(measure, "aggregate_type", None)
                field = measure.get("field_name") if isinstance(measure, dict) else getattr(measure, "field_name", None)
                # Use the actual SQL field/expression if available
                sql_expr = measure.get("sql") if isinstance(measure, dict) else getattr(measure, "sql", None)
                dialect_sql = measure.get("dialect_sql") if isinstance(measure, dict) else getattr(measure, "dialect_sql", None)
                # Prefer dialect_sql, then sql, then build from field
                raw_expr = dialect_sql or sql_expr
                if raw_expr:
                    # Remove ${...} if present
                    if isinstance(raw_expr, str):
                        import re
                        raw_expr = re.sub(r'\$\{([^}]+)\}', r'\1', raw_expr)
                    expr = raw_expr
                else:
                    # Fallback to building expression from field and agg_type
                    if isinstance(raw_expr, str):
                        expr_str = raw_expr.strip()
                        # Remove ${...}
                        if expr_str.startswith("${") and expr_str.endswith("}"):
                            expr_str = expr_str[2:-1]
                        # Remove view prefix if present
                        if "." in expr_str:
                            expr_str = expr_str.split(".")[-1]
                        # Remove nested aggregation if present (e.g., SUM(...))
                        match = re.match(r"[A-Z]+\((.*)\)", expr_str)
                        if match:
                            expr_str = match.group(1)
                        expr_str = expr_str.strip()
                        # Remove all leading/trailing non-alphanumeric/underscore/dot characters
                        expr_str = re.sub(r'^[^\w.]+|[^\w.]+$', '', expr_str)
                        # Remove trailing error-handling patterns like ', 0)', ',0)', ', 0', ',0'
                        expr_str = re.sub(r',\s*0\)?$', '', expr_str)
                        # Remove any unmatched closing braces/parentheses at the end
                        expr_str = re.sub(r'[)}]+$', '', expr_str)
                    else:
                        expr_str = raw_expr
                    # For COUNT, use COUNT(*) if field is 'count', 'id', or missing
                    if agg_type == "COUNT" and (not field or field.lower() in ("count", "id", "*")):
                        expr = "COUNT(*)"
                    elif agg_type == "COUNT_DISTINCT" and expr_str:
                        expr = f"COUNT(DISTINCT {expr_str})"
                    else:
                        expr = f"{agg_type}({expr_str})" if agg_type and expr_str else field
                # Use fully qualified name as left, actual SQL expression as right
                fully_scoped = measure.get('fully_qualified_name') if isinstance(measure, dict) else getattr(measure, 'fully_qualified_name', None)
                field_name = measure.get('field_name') if isinstance(measure, dict) else getattr(measure, 'field_name', None)
                semantic_view.add_metric(fully_scoped, expr, synonyms=measure.get("synonyms") if isinstance(measure, dict) else measure.synonyms, comment=measure.get("description") if isinstance(measure, dict) else measure.description)
    for relationship in relationships:
        rel_id = relationship["id"] if isinstance(relationship, dict) else relationship.id
        if rel_id not in selected_relationships:
            continue
        on = relationship["on"] if isinstance(relationship, dict) else relationship.on
        operands = on["operands"] if isinstance(on, dict) else on.operands
        if not operands or not (operands[0]["field_name"] if isinstance(operands[0], dict) else operands[0].field_name):
            continue
        left_view_name = relationship["left_view_name"] if isinstance(relationship, dict) else relationship.left_view_name
        right_view_name = relationship["right_view_name"] if isinstance(relationship, dict) else relationship.right_view_name
        field_name = operands[0]["field_name"] if isinstance(operands[0], dict) else operands[0].field_name
        semantic_view.add_relationship(rel_id, left_view_name, field_name, right_view_name)
    print("Tables in semantic_view:", semantic_view.tables)
    return semantic_view

# --- Streamlit UI ---
st.set_page_config(
    page_title="Omni to Semantic Views Generator",
    page_icon="🔗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Light mode toggle
col1, col2 = st.columns([3, 1])
with col1:
    st.title("🔗 Omni to Semantic Views Generator")
with col2:
    st.markdown("### Theme")
    light_mode = st.toggle("Light Mode", value=False, key="light_mode")

st.markdown("---")

omni_url = st.text_input("Omni URL", "https://your-omni-instance.com")
api_key = st.text_input("API Key", type="password")
model_id = st.text_input("Model ID")
topic_name = st.text_input("Topic Name", help="You can find topic names in the Omni UI under your model.")

# Add custom CSS for larger checkboxes, expanders, and font, plus light mode
if light_mode:
    st.markdown("""
        <style>
        /* Light mode styling */
        .main {
            background-color: #ffffff;
            color: #262730;
        }
        .stApp {
            background-color: #ffffff;
        }
        /* Multiselect dropdown: force white text on black background */
        .stMultiselect, .stMultiselect * {
            background: #262730 !important;
            color: #fff !important;
        }
        .stMultiselect [data-baseweb="select"],
        .stMultiselect [data-baseweb="select"] *,
        .stMultiselect [data-baseweb="option"],
        .stMultiselect [data-baseweb="option"] *,
        .stMultiselect [data-baseweb="tag"],
        .stMultiselect [data-baseweb="tag"] *,
        .stMultiselect input {
            background: #262730 !important;
            color: #fff !important;
            border-color: #fff !important;
        }
        .stMultiselect [data-baseweb="option"]:hover {
            background: #444 !important;
            color: #fff !important;
        }
        .stMultiselect [data-baseweb="popover"] {
            background: #262730 !important;
            color: #fff !important;
            border: 1.5px solid #fff !important;
        }
        .stMultiselect [data-baseweb="tag"] {
            background: #444 !important;
            color: #fff !important;
            border: 1.5px solid #fff !important;
        }
        .stMultiselect input {
            color: #fff !important;
        }
        /* Add a white border to the dropdown for contrast */
        .stMultiselect > div > div > div {
            border: 1.5px solid #fff !important;
        }
        </style>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
        <style>
        /* Dark mode styling */
        .main {
            background-color: #0e1117;
            color: #fafafa;
        }
        .stApp {
            background-color: #0e1117;
        }
        /* Make all text light and readable in dark mode */
        h1, h2, h3, h4, h5, h6, p, label, span, div {
            color: #fafafa !important;
        }
        /* Specific text elements */
        .stMarkdown, .stText, .stLabel {
            color: #fafafa !important;
        }
        .stTextInput > div > div > input {
            background-color: #262730;
            color: #fafafa;
        }
        .stSelectbox > div > div > div {
            background-color: #262730;
            color: #fafafa;
        }
        .stMultiselect > div > div > div {
            background-color: #262730;
            color: #fafafa;
        }
        /* Make dropdown options more readable */
        .stMultiselect .stSelectbox > div > div > div > div {
            background-color: #262730 !important;
            color: #fafafa !important;
        }
        .stMultiselect .stSelectbox > div > div > div > div > div {
            background-color: #262730 !important;
            color: #fafafa !important;
        }
        /* Dropdown options */
        .stMultiselect .stSelectbox > div > div > div > div > div > div {
            background-color: #262730 !important;
            color: #fafafa !important;
        }
        /* Selected items */
        .stMultiselect .stSelectbox > div > div > div > div > div > div > div {
            background-color: #4a4a4a !important;
            color: #fafafa !important;
        }
        /* Dropdown menu */
        .stMultiselect [data-baseweb="popover"] {
            background-color: #262730 !important;
            color: #fafafa !important;
        }
        .stMultiselect [data-baseweb="popover"] > div {
            background-color: #262730 !important;
            color: #fafafa !important;
        }
        .stButton > button {
            background-color: #ff4b4b;
            color: #ffffff;
            font-weight: bold;
            font-size: 1.1em;
        }
        .stButton > button:hover {
            background-color: #ff3333;
            color: #ffffff;
        }
        .stExpander {
            background-color: #262730;
            border: 1px solid #4a4a4a;
        }
        .stExpanderHeader {
            background-color: #262730;
            color: #fafafa;
        }
        .stCheckbox > label {
            color: #fafafa;
        }
        .stCodeBlock {
            background-color: #262730;
            border: 1px solid #4a4a4a;
        }
        /* Larger fonts and spacing */
        .stMultiSelect [data-baseweb="tag"], .stCheckbox, .stExpander {
            font-size: 1.1em;
        }
        .stExpanderHeader {
            font-size: 1.2em;
        }
        .stCheckbox > label {
            font-size: 1.1em;
        }
        .stExpanderContent {
            padding-left: 1.5em;
        }
        /* --- MULTISELECT DROPDOWN: FORCE WHITE TEXT ON BLACK (LIGHT MODE) --- */
        .stMultiselect > div > div > div {
            background-color: #262730 !important;
            color: #ffffff !important;
        }
        .stMultiselect * {
            color: #ffffff !important;
        }
        /* Input field */
        .stMultiselect [data-baseweb="base-input"] {
            color: #ffffff !important;
            background-color: #262730 !important;
        }
        .stMultiselect [data-baseweb="base-input"] input {
            color: #ffffff !important;
            background-color: #262730 !important;
        }
        /* Dropdown menu and options */
        .stMultiselect [data-baseweb="popover"] {
            background-color: #262730 !important;
        }
        .stMultiselect [data-baseweb="option"] {
            background-color: #262730 !important;
            color: #ffffff !important;
        }
        .stMultiselect [data-baseweb="option"]:hover {
            background-color: #4a4a4a !important;
            color: #ffffff !important;
        }
        /* Selected tags */
        .stMultiselect [data-baseweb="tag"] {
            background-color: #4a4a4a !important;
            color: #ffffff !important;
        }
        .stMultiselect [data-baseweb="tag"] span {
            color: #ffffff !important;
        }
        /* Extra: override any span, div, label, p inside multiselect */
        .stMultiselect div, .stMultiselect span, .stMultiselect p, .stMultiselect label {
            color: #ffffff !important;
        }
        /* --- END MULTISELECT DROPDOWN WHITE TEXT ON BLACK (LIGHT MODE) --- */
        /* --- Light Mode Multiselect Force White Text Fix --- */
        .stMultiselect > div > div > div {
            background-color: #262730 !important;
            color: #ffffff !important;
        }
        .stMultiselect [data-baseweb="select"] {
            background-color: #262730 !important;
            color: #ffffff !important;
        }
        .stMultiselect [data-baseweb="select"] div,
        .stMultiselect [data-baseweb="select"] span,
        .stMultiselect [data-baseweb="select"] p,
        .stMultiselect [data-baseweb="select"] label {
            color: #ffffff !important;
        }
        .stMultiselect [data-baseweb="option"] {
            background-color: #262730 !important;
            color: #ffffff !important;
        }
        .stMultiselect [data-baseweb="option"]:hover {
            background-color: #444444 !important;
            color: #ffffff !important;
        }
        .stMultiselect [data-baseweb="tag"] {
            background-color: #444444 !important;
            color: #ffffff !important;
        }
        .stMultiselect [data-baseweb="tag"] span {
            color: #ffffff !important;
        }
        .stMultiselect input {
            color: #ffffff !important;
            background-color: #262730 !important;
        }
        /* End Light Mode Multiselect Force White Text Fix */
        </style>
    """, unsafe_allow_html=True)

if st.button("Fetch Topic Fields"):
    if not all([omni_url, api_key, model_id, topic_name]):
        st.error("Please fill in all fields.")
    else:
        try:
            client = OmniAPI(api_key=api_key, base_url=omni_url)
            topic_data = get_topic(client, model_id, topic_name)
            # Ensure views and relationships are defined before use
            views = topic_data["views"] if isinstance(topic_data, dict) else topic_data.views
            relationships = topic_data.get("relationships", []) if isinstance(topic_data, dict) else topic_data.relationships
            # Group fields by view
            view_dict = {}
            for view in views:
                view_name = view["name"] if isinstance(view, dict) else view.name
                dims = view["dimensions"] if isinstance(view, dict) else view.dimensions
                measures = view["measures"] if isinstance(view, dict) else view.measures
                dim_list = []
                for d in dims:
                    fqfn = d["fully_qualified_name"] if isinstance(d, dict) else d.fully_qualified_name
                    label = d.get('field_name', fqfn.split('.')[-1])
                    dim_list.append({"label": label, "fqfn": fqfn})
                meas_list = []
                for m in measures:
                    fqfn = m["fully_qualified_name"] if isinstance(m, dict) else m.fully_qualified_name
                    label = m.get('field_name', fqfn.split('.')[-1])
                    meas_list.append({"label": label, "fqfn": fqfn})
                view_dict[view_name] = {"dimensions": dim_list, "measures": meas_list}
            # Relationships with more readable labels
            all_relationships = []
            rel_label_to_id = {}
            for r in relationships:
                rel_id = r["id"] if isinstance(r, dict) else r.id
                left = r["left_view_name"] if isinstance(r, dict) else r.left_view_name
                right = r["right_view_name"] if isinstance(r, dict) else r.right_view_name
                label = f"{rel_id}: {left} → {right}"
                all_relationships.append(label)
                rel_label_to_id[label] = rel_id
            # Store in session state
            st.session_state["topic_data"] = topic_data
            st.session_state["view_dict"] = view_dict
            st.session_state["all_relationships"] = all_relationships
            st.session_state["rel_label_to_id"] = rel_label_to_id
            st.session_state["all_views"] = list(view_dict.keys())
            st.session_state["relationship_objs"] = relationships
            st.session_state["all_relationships"] = [rel["id"] if isinstance(rel, dict) else rel.id for rel in relationships]
            st.success("Fields loaded! Now select and generate.")
        except Exception as e:
            st.error(f"Failed to fetch topic fields: {e}")
            st.text(traceback.format_exc())

# Initialize session state variables if they don't exist
if "all_views" not in st.session_state:
    st.session_state["all_views"] = []
if "view_dict" not in st.session_state:
    st.session_state["view_dict"] = {}
if "all_relationships" not in st.session_state:
    st.session_state["all_relationships"] = []
if "relationship_objs" not in st.session_state:
    st.session_state["relationship_objs"] = []

# View selection
selected_views = st.multiselect("Select Views", st.session_state["all_views"], key="selected_views")

# Grouped field selection by view
selected_dimensions = []
selected_measures = []
if selected_views and st.session_state["view_dict"]:
    for view in selected_views:
        if view in st.session_state["view_dict"]:
            with st.expander(f"Fields for {view}", expanded=True):
                dims = st.session_state["view_dict"][view]["dimensions"]
                st.markdown("**Dimensions**")
                for d in dims:
                    checked = st.checkbox(d["label"], value=True, key=f"dim_{view}_{d['fqfn']}")
                    if checked:
                        selected_dimensions.append(d["fqfn"])
                meas = st.session_state["view_dict"][view]["measures"]
                st.markdown("**Measures**")
                for m in meas:
                    checked = st.checkbox(m["label"], value=True, key=f"meas_{view}_{m['fqfn']}")
                    if checked:
                        selected_measures.append(m["fqfn"])

# Relationships
if st.session_state["relationship_objs"]:
    # Build relationship label-to-id mapping for user-friendly selection
    relationship_objs = st.session_state["relationship_objs"]
    relationship_labels = [f"{rel['id']}: {rel['left_view_name']} → {rel['right_view_name']}" for rel in relationship_objs]
    label_to_id = {label: rel['id'] for label, rel in zip(relationship_labels, relationship_objs)}
    
    selected_rel_labels = st.multiselect("Select Relationships", relationship_labels, key="selected_relationships")
    selected_relationships = [label_to_id[label] for label in selected_rel_labels]
else:
    selected_relationships = []

# When generating the semantic view, use selected_relationships (IDs)
if st.button("Generate Semantic View"):
    selected_views = st.session_state.get('selected_views', [])
    # selected_dimensions and selected_measures are already collected above
    # selected_relationships is now the list of IDs
    if not all([omni_url, api_key, model_id, topic_name]):
        st.error("Please fill in all fields.")
    elif not (selected_views):
        st.error("Please fetch and select fields first.")
    else:
        try:
            client = OmniAPI(api_key=api_key, base_url=omni_url)
            topic_data = get_topic(client, model_id, topic_name)
            semantic_view = sematic_view_from_topic(topic_data, selected_dimensions, selected_measures, selected_relationships, selected_views)
            sql = semantic_view.generate_sql()
            st.code(sql, language="sql")
            st.success("Semantic View Generated!")
        except Exception as e:
            st.error(f"Failed to generate semantic view: {e}")
            st.text(traceback.format_exc()) 