# Contributing Guide

Guidelines for contributing to the Statistical Arbitrage Trading System.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Coding Standards](#coding-standards)
- [Pull Request Process](#pull-request-process)
- [Issue Guidelines](#issue-guidelines)
- [Documentation](#documentation)

---

## Code of Conduct

### Our Standards

- **Be Respectful**: Treat everyone with respect
- **Be Constructive**: Provide constructive feedback
- **Be Patient**: Help others learn and grow
- **Be Professional**: Keep discussions professional

### Unacceptable Behavior

- Harassment or discrimination
- Trolling or insulting comments
- Public or private harassment
- Other unethical conduct

---

## Getting Started

### Prerequisites

- Python 3.10+
- Git
- Text editor (VS Code recommended)
- Terminal/Command line

### Fork and Clone

```bash
# Fork the repository on GitHub

# Clone your fork
git clone https://github.com/<your-username>/ForexConnectAPI.git
cd ForexConnectAPI/statistical_arbitrage

# Add upstream remote
git remote add upstream https://github.com/original/ForexConnectAPI.git
```

### Create Branch

```bash
# Create feature branch
git checkout -b feature/your-feature-name

# Or bug fix branch
git checkout -b fix/issue-description
```

---

## Development Setup

### 1. Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # macOS/Linux
# or
venv\Scripts\activate  # Windows
```

### 2. Install Dependencies

```bash
# Production dependencies
pip install -r requirements.txt

# Development dependencies
pip install -r requirements-dev.txt
```

### 3. Install Pre-commit Hooks

```bash
pre-commit install
```

### 4. Verify Setup

```bash
# Run tests
pytest

# Run linting
flake8 src/

# Format code
black src/
```

---

## Coding Standards

### Python Style

Follow PEP 8 with these exceptions:

- **Line Length**: 100 characters (not 79)
- **Docstrings**: Google style
- **Imports**: Sorted by group (stdlib, third-party, local)

### Example

```python
"""Module docstring.

Brief description of the module.
"""

import os
import sys
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from src.strategy.base import BaseStrategy
from src.data.loader import DataLoader


class StatisticalArbitrageStrategy(BaseStrategy):
    """Statistical arbitrage strategy for correlated pairs.
    
    This strategy exploits temporary price deviations between
    highly correlated currency pairs.
    
    Attributes:
        lookback: Rolling window for z-score calculation.
        entry_threshold: Z-score threshold for entry.
    """
    
    def __init__(
        self,
        lookback: int = 15,
        entry_threshold: float = 2.2,
        exit_threshold: float = 0.4,
        stop_loss: float = 3.0,
    ):
        """Initialize the strategy.
        
        Args:
            lookback: Rolling window size in hours.
            entry_threshold: Z-score for entry signals.
            exit_threshold: Z-score for exit signals.
            stop_loss: Z-score for stop loss.
        """
        self.lookback = lookback
        self.entry_threshold = entry_threshold
        self.exit_threshold = exit_threshold
        self.stop_loss = stop_loss
    
    def calculate_spread(
        self,
        eurusd: pd.Series,
        gbpusd: pd.Series,
    ) -> tuple[pd.Series, pd.Series]:
        """Calculate spread and correlation.
        
        Args:
            eurusd: EUR/USD price series.
            gbpusd: GBP/USD price series.
            
        Returns:
            Tuple of (z_score, correlation) series.
        """
        # Implementation here
        pass
```

### Type Hints

Always use type hints:

```python
# Good
def process_data(data: pd.DataFrame) -> Dict[str, float]:
    pass

# Bad
def process_data(data):
    pass
```

### Docstrings

Use Google-style docstrings:

```python
def complex_function(
    param1: str,
    param2: int,
    param3: Optional[List[float]] = None,
) -> Dict[str, Any]:
    """Brief description of function.
    
    Longer description if needed. Explains the purpose
    and behavior in more detail.
    
    Args:
        param1: Description of param1.
        param2: Description of param2.
        param3: Description of param3.
        
    Returns:
        Description of return value.
        
    Raises:
        ValueError: When invalid input.
        
    Example:
        >>> result = complex_function("test", 42)
        >>> print(result)
        {'status': 'ok'}
    """
    pass
```

### Error Handling

Use custom exceptions:

```python
from src.exceptions import DataError, StrategyError

def load_data(path: str) -> pd.DataFrame:
    """Load data from file.
    
    Args:
        path: Path to data file.
        
    Returns:
        Loaded DataFrame.
        
    Raises:
        DataError: If file not found or invalid format.
    """
    try:
        return pd.read_csv(path)
    except FileNotFoundError:
        raise DataError(f"Data file not found: {path}")
    except pd.errors.ParserError:
        raise DataError(f"Invalid data format: {path}")
```

### Logging

Use structured logging:

```python
import logging

logger = logging.getLogger(__name__)

def execute_trade(signal: str, amount: float):
    """Execute a trade."""
    logger.info(
        "Executing trade",
        extra={
            "signal": signal,
            "amount": amount,
            "timestamp": pd.Timestamp.now(),
        }
    )
```

---

## Testing

### Test Structure

```
tests/
├── unit/
│   ├── test_strategy.py
│   ├── test_backtest.py
│   └── test_data.py
├── integration/
│   ├── test_full_backtest.py
│   └── test_paper_trading.py
└── conftest.py
```

### Writing Tests

```python
import pytest
from src.strategy.statistical_arb import StatisticalArbitrageStrategy


class TestStatisticalArbitrageStrategy:
    """Tests for StatisticalArbitrageStrategy."""
    
    @pytest.fixture
    def strategy(self):
        """Create strategy instance."""
        return StatisticalArbitrageStrategy(
            lookback=15,
            entry_threshold=2.2,
            exit_threshold=0.4,
            stop_loss=3.0,
        )
    
    @pytest.fixture
    def sample_data(self):
        """Create sample price data."""
        dates = pd.date_range('2025-01-01', periods=100, freq='H')
        return pd.DataFrame({
            'DateTime': dates,
            'Open': np.random.randn(100).cumsum() + 100,
            'High': np.random.randn(100).cumsum() + 101,
            'Low': np.random.randn(100).cumsum() + 99,
            'Close': np.random.randn(100).cumsum() + 100,
            'Volume': np.random.randint(1000, 10000, 100),
        })
    
    def test_initialization(self, strategy):
        """Test strategy initialization."""
        assert strategy.lookback == 15
        assert strategy.entry_threshold == 2.2
    
    def test_calculate_spread(self, strategy, sample_data):
        """Test spread calculation."""
        z_score, correlation = strategy.calculate_spread(
            sample_data['Close'],
            sample_data['Close'] * 1.1,
        )
        assert len(z_score) == len(sample_data)
        assert not z_score.isna().all()
    
    def test_generate_buy_signal(self, strategy):
        """Test buy signal generation."""
        signal = strategy.generate_signal(-2.5, 0.8)
        assert signal == Signal.BUY_SPREAD
    
    def test_generate_sell_signal(self, strategy):
        """Test sell signal generation."""
        signal = strategy.generate_signal(2.5, 0.8)
        assert signal == Signal.SELL_SPREAD
    
    def test_hold_signal_low_correlation(self, strategy):
        """Test hold signal when correlation too low."""
        signal = strategy.generate_signal(-2.5, 0.4)
        assert signal == Signal.HOLD
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src/

# Run specific test
pytest tests/unit/test_strategy.py

# Run with verbose output
pytest -v

# Run matching pattern
pytest -k "test_buy"
```

---

## Pull Request Process

### Before Submitting

1. **Update from upstream**
```bash
git fetch upstream
git rebase upstream/main
```

2. **Run tests**
```bash
pytest
flake8 src/
black --check src/
```

3. **Update documentation**
- Add docstrings to new functions
- Update README if needed
- Add to CHANGELOG

### PR Template

```markdown
## Description
Brief description of changes.

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
- [ ] Unit tests added/updated
- [ ] Integration tests pass
- [ ] Manual testing completed

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-reviewed code
- [ ] Documentation updated
- [ ] No new warnings introduced
```

### Commit Messages

Use conventional commits:

```
feat: Add new parameter optimization

- Implement grid search for strategy parameters
- Add parallel processing support
- Update documentation

Closes #123
```

```
fix: Resolve data loading issue

- Handle missing DateTime column
- Add validation for required columns
- Improve error messages

Fixes #456
```

```
docs: Update API documentation

- Add missing parameter descriptions
- Fix example code
- Improve formatting
```

### PR Review

After submitting:

1. Wait for CI checks to pass
2. Address review comments
3. Make requested changes
4. Squash commits if requested

---

## Issue Guidelines

### Bug Reports

```markdown
**Bug Description**
Clear description of the bug.

**Steps to Reproduce**
1. Step 1
2. Step 2
3. Step 3

**Expected Behavior**
What should happen.

**Actual Behavior**
What actually happens.

**Environment**
- OS: macOS 14.0
- Python: 3.11.2
- Package version: 1.0.0

**Error Message**
```
Traceback (most recent call last):
  ...
```

**Additional Context**
Any other relevant information.
```

### Feature Requests

```markdown
**Feature Description**
Clear description of the feature.

**Use Case**
Why is this feature needed?

**Proposed Solution**
How should it work?

**Alternatives Considered**
Other approaches considered.

**Additional Context**
Any other relevant information.
```

---

## Documentation

### API Documentation

All public functions must have docstrings:

```python
def public_function(param1: str, param2: int) -> bool:
    """Brief description.
    
    Longer description if needed.
    
    Args:
        param1: Description.
        param2: Description.
        
    Returns:
        Description.
        
    Raises:
        ValueError: When invalid.
    """
    pass
```

### Update Documentation

```bash
# Build docs (if using Sphinx)
cd docs/
make html

# View docs
open _build/html/index.html
```

### README Updates

Update README when:
- Adding new features
- Changing API
- Adding new examples
- Updating requirements

---

## Project Structure

```
statistical_arbitrage/
├── src/                      # Source code
│   ├── strategy/            # Strategy implementations
│   ├── backtesting/         # Backtesting engine
│   ├── paper_trading/       # Paper trading
│   ├── data/                # Data handling
│   ├── risk/                # Risk management
│   ├── execution/           # Order execution
│   ├── monitoring/          # Monitoring/alerts
│   └── utils/               # Utilities
├── tests/                   # Test suite
│   ├── unit/               # Unit tests
│   └── integration/        # Integration tests
├── docs/                    # Documentation
├── scripts/                 # Utility scripts
├── config/                  # Configuration
├── data/                    # Data files
├── results/                 # Backtest results
├── paper_trading_results/   # Paper trading results
└── logs/                    # Log files
```

---

## Development Workflow

### 1. Pick an Issue

- Browse open issues
- Comment to claim issue
- Ask questions if unclear

### 2. Create Branch

```bash
git checkout -b feature/issue-name
```

### 3. Develop

- Write code
- Write tests
- Update documentation

### 4. Test

```bash






/p::

15{4

124:  061: 
38-1,0
-2.0
-3.0
-4.0
-5.0

# Expected win rate distribution
Win Rate: 50%
```

### 5. Submit PR

- Push branch
- Create pull request
- Fill out template
- Wait for review

### 6. Address Feedback

- Make requested changes
- Push updates
- Respond to comments

### 7. Merge

- PR approved and merged
- Branch deleted
- Issue closed

---

## Code Review Checklist

### Functionality
- [ ] Code does what it's supposed to do
- [ ] Edge cases handled
- [ ] Error handling appropriate

### Code Quality
- [ ] Follows coding standards
- [ ] No unnecessary complexity
- [ ] DRY (Don't Repeat Yourself)

### Testing
- [ ] Tests cover new code
- [ ] Tests pass
- [ ] Edge cases tested

### Documentation
- [ ] Docstrings complete
- [ ] README updated if needed
- [ ] Comments explain "why" not "what"

### Performance
- [ ] No obvious inefficiencies
- [ ] Memory usage reasonable
- [ ] No unnecessary computations

---

## Release Process

### Versioning

Use semantic versioning: `MAJOR.MINOR.PATCH`

- **MAJOR**: Breaking changes
- **MINOR**: New features, backwards compatible
- **PATCH**: Bug fixes

### Changelog

Update CHANGELOG.md:

```markdown
## [1.1.0] - 2026-04-01

### Added
- Walk-forward analysis
- Parameter optimization

### Changed
- Improved data loading performance

### Fixed
- Data alignment issue
```

### Release Steps

1. Update version in `pyproject.toml`
2. Update CHANGELOG.md
3. Create release tag
4. Push to GitHub
5. Create GitHub release

---

## Getting Help

### Questions

- Check documentation first
- Search existing issues
- Ask in discussions

### Communication

- **Issues**: Bug reports, feature requests
- **Discussions**: Questions, ideas
- **Email**: For security issues only

---

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

## Thank You

Thank you for contributing to the Statistical Arbitrage Trading System!
