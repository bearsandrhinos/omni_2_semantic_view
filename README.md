# Omni to Semantic Views Generator

A Streamlit web application that converts Omni topics into Snowflake semantic views. This tool allows you to connect to your Omni instance, fetch topic data, and generate Snowflake semantic view SQL code.

## Features

- **Omni Integration**: Connect to your Omni instance using API credentials
- **Topic Selection**: Browse and select topics from your Omni models
- **Field Selection**: Choose specific dimensions, measures, and relationships from topics
- **SQL Generation**: Generate Snowflake semantic view SQL with proper syntax
- **Modern UI**: Clean, responsive interface with light/dark mode toggle

## Prerequisites

- Python 3.8+
- Access to an Omni instance
- Omni API key
- Model ID and Topic name from your Omni instance

## Installation

1. Clone or download this repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. **Start the application**:
   ```bash
   python -m streamlit run omni_semantic_view_app.py
   ```

2. **Configure connection**:
   - Enter your Omni URL (e.g., `https://your-omni-instance.com`)
   - Provide your API key
   - Enter the Model ID
   - Enter the Topic name

3. **Fetch topic data**:
   - Click "Fetch Topic Fields" to load the topic structure
   - The application will display available views, dimensions, measures, and relationships

4. **Select components**:
   - Choose which views to include in your semantic view
   - Select specific dimensions and measures for each view
   - Choose relationships between views

5. **Generate SQL**:
   - Click "Generate Semantic View" to create the Snowflake semantic view SQL
   - Copy the generated SQL and execute it in your Snowflake environment

## Application Structure

```
omni_2_semantic_view/
├── omni_semantic_view_app.py    # Main Streamlit application
├── models/
│   └── topic.py                 # Pydantic models for topic data
├── requirements.txt              # Python dependencies
└── README.md                    # This file
```

## Key Components

### SnowflakeSemanticView Class
- Handles the construction of semantic view objects
- Manages tables, relationships, dimensions, and metrics
- Generates properly formatted Snowflake SQL

### Topic Processing
- Fetches topic data from Omni API
- Processes views, dimensions, measures, and relationships
- Handles both dictionary and Pydantic model responses

### UI Features
- **Light/Dark Mode**: Toggle between themes
- **Multi-select Dropdowns**: Easy selection of multiple components
- **Expandable Sections**: Organized field selection by view
- **Real-time Validation**: Ensures all required fields are filled

## Generated SQL Structure

The application generates Snowflake semantic view SQL with the following structure:

```sql
CREATE OR REPLACE SEMANTIC VIEW OMNI__{topic_name}

TABLES (
  {view_name} AS {fully_qualified_table_name} PRIMARY KEY ({primary_key}),
  ...
)

RELATIONSHIPS (
  {relationship_name} AS
    {source_table} ({key}) REFERENCES {target_table},
  ...
)

DIMENSIONS (
  {dimension_name} AS {expression} COMMENT = '{description}',
  ...
)

METRICS (
  {metric_name} AS {aggregation_expression} COMMENT = '{description}',
  ...
)

COMMENT = '{view_comment}';
```

## Troubleshooting

### Common Issues

1. **Connection Errors**: Verify your Omni URL and API key
2. **Missing Fields**: Ensure all required fields (URL, API key, Model ID, Topic name) are filled
3. **Empty Results**: Check that your topic contains views, dimensions, and measures
4. **SQL Generation Errors**: Verify that selected components are compatible

### Debug Information

The application includes debug logging to help troubleshoot issues:
- Check the browser console for JavaScript errors
- Review the Streamlit logs for Python errors
- Verify API responses in the network tab

## Dependencies

- `streamlit`: Web application framework
- `requests`: HTTP client for API calls
- `omni-python-sdk`: Official Omni Python SDK
- `pyyaml`: YAML parsing (if needed for configuration)

## Contributing

Feel free to submit issues, feature requests, or pull requests to improve this tool.

## License

This project is open source and available under the MIT License. 