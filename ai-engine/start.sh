#!/bin/bash
# DeepGuard AI Engine — Startup Script
# Models are expected in saved_models/deepguard_improved_models/ (+ saved_models/GNN/saved_models/ for the optional GNN)

echo "🛡️  DeepGuard AI Engine"
echo "================================"

# Check Python
python3 --version || { echo "❌ Python 3 required"; exit 1; }

# Create virtualenv if not exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate

# Install dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt -q

# Check model artifacts (default location — override with MODEL_PATH in .env)
MODEL_DIR="saved_models/deepguard_improved_models"
if [ ! -f "$MODEL_DIR/model_metadata.json" ] && [ ! -f "saved_models/model_metadata.json" ]; then
    echo ""
    echo "⚠️  WARNING: trained models not found in ai-engine/$MODEL_DIR/"
    echo "   The AI engine will run in DEMO MODE with random predictions."
    echo "   To use real models:"
    echo "   1. Run notebooks/02_Model_Training_and_Evaluation.ipynb in Colab"
    echo "   2. Extract deepguard_improved_models.zip into ai-engine/$MODEL_DIR/"
    echo "   3. (Optional GNN) extract deepguard_gnn_model.zip into ai-engine/saved_models/GNN/saved_models/"
    echo "   4. Check it worked:  python verify_models.py"
    echo ""
    mkdir -p "$MODEL_DIR"
fi

# Copy .env if not exists
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "📝 Created .env from .env.example — please edit it"
fi

echo ""
echo "🚀 Starting FastAPI server on http://localhost:8000"
echo "📖 API docs: http://localhost:8000/docs"
echo ""

uvicorn main:app --reload --host 0.0.0.0 --port 8000
