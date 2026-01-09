# Lead Gen AI Engineer Assignment

## Introduction
The goal of this project is to build a conversational AI assistant that can answer questions based on a collection of documents (PDFs, text files, etc.). The focus is not just on the end functionality, but also on demonstrating sound engineering practices and thoughtful design choices around the conversational AI system.

## Architecture Overview
[TODO: Add a simple high-level architecture diagram once the design is more concrete]

## RAG/LLM Design Decisions

### Document Chunking Strategy
For the vector indexing strategy, we will chunk the documents into 512-token segments with a 50% overlap. This allows us to capture contextual information while maintaining a reasonable index size and retrieval performance.

The reasoning behind this choice is:
- 512 tokens is a common input length for many language models, allowing us to leverage their capabilities effectively.
- The 50% overlap ensures that relevant information is not lost across chunk boundaries, improving the retrieval quality.
- This strategy balances the tradeoffs between index size, retrieval speed, and contextual understanding.

### Embedding Model and LLM Selection
We have selected the use of the Anthropic Claude language model and the corresponding embedding model. This choice is based on the following factors:

- **Cost and Performance**: The Claude model offers a good balance of cost and performance, with reasonable pricing and low latency for our use case.
- **Domain Fit**: The Claude model is a general-purpose language model that can handle a wide range of topics, making it a suitable choice for our lead generation application.
- **Accuracy**: The Claude model has demonstrated strong performance on a variety of language tasks, which is crucial for providing accurate and relevant responses.
- **Anthropic Integration**: By using an Anthropic-provided model, we can leverage their ongoing research and development in this space, as well as potential future improvements and support.

### Retrieval Approach
Our retrieval approach will use a combination of top-k and similarity threshold strategies:

1. **Top-k Retrieval**: We will retrieve the top-k most relevant chunks from the document collection based on the cosine similarity between the user's query and the chunk embeddings.
2. **Similarity Threshold**: We will apply a minimum similarity threshold to the retrieved chunks to ensure that only the most relevant information is used in the response generation.
3. **Re-ranking**: Additionally, we will implement a re-ranking step to further refine the retrieved chunks based on additional relevance signals, such as term frequency-inverse document frequency (TF-IDF) scores.

This hybrid approach allows us to balance coverage and precision, ensuring that the most relevant information is selected while also maintaining high-quality responses.

### Prompt Engineering and Context Management
Our prompt engineering and context management approach will focus on providing the chatbot with the necessary context and task-specific instructions to generate high-quality responses. This will include:

1. **System Prompt**: A detailed prompt that sets the stage for the chatbot's role and capabilities, as well as any relevant background information.
2. **Few-Shot Examples**: Including a small set of exemplary question-answer pairs to demonstrate the desired chatbot behavior.
3. **Context Assembly**: Intelligently assembling the relevant context from the retrieved document chunks, taking into account token limits and truncation strategies.

By carefully structuring our prompts and managing the context, we aim to ensure that the chatbot's responses are grounded in the provided documents and directly address the user's queries.

### Guardrails and Quality Controls
To ensure the chatbot provides relevant and trustworthy responses, we will implement the following safeguards and quality controls:

1. **Relevance Checking**: We will implement a relevance checking mechanism to verify that the chatbot's responses are grounded in the provided documents and are directly addressing the user's query.
2. **Fallback Responses**: In cases where the chatbot is unable to provide a satisfactory answer, we will have a set of fallback responses to handle ambiguous queries or cases where the required information is not available in the dataset.
3. **Source Attribution**: The chatbot's responses will include clear attribution to the source documents, allowing users to understand the provenance of the information.
4. **Response Validation**: We will implement various validation checks, such as monitoring for hallucinated content, factual inconsistencies, or inappropriate language, to ensure the quality of the chatbot's responses.

By incorporating these safeguards and quality controls, we aim to deliver a trustworthy and reliable conversational AI assistant to our users.

## Engineering Practices

### Branching Strategy
We will use a Git-flow-inspired branching strategy for this project:

- **main**: The main production-ready branch. All completed features will be merged into this branch.
- **develop**: The main development branch. New features and bug fixes will be branched off from here and merged back in.
- **feature/\<feature-name\>**: Feature branches for implementing new functionality. These will be merged into the develop branch when complete.
- **bugfix/\<issue-number\>**: Branches for fixing bugs. These will also be merged into the develop branch.

This branching strategy allows us to maintain a clear separation between completed, tested features and ongoing development work. It also provides a well-defined process for integrating changes into the codebase.

### Commit Messages
We will follow these guidelines for writing effective Git commit messages:

1. **Separate subject from body with a blank line**
2. **Limit the subject line to 50 characters**
3. **Capitalize the subject line**
4. **Do not end the subject line with a period**
5. **Use the imperative mood in the subject line** (e.g., "Add feature", "Fix bug", "Refactor code")
6. **Wrap the body at 72 characters**
7. **Use the body to explain what and why, not how**

Following these guidelines will help maintain a clear, consistent, and informative commit history, which is crucial for understanding the evolution of the codebase.

### Containerization
The application will be packaged as a Docker container, allowing for easy deployment and reproducibility. The `docker-compose.yml` file will provide instructions for spinning up the complete system, including any necessary dependencies.

### Testing
We will implement a comprehensive test suite, including both unit tests and integration tests. The unit tests will cover individual components and modules, while the integration tests will verify the end-to-end functionality of the system.

### Database and State Management
If required, we will set up a database or other state management solution to persist relevant data, such as user interaction history or model training checkpoints. Any necessary database initialization scripts will be included in the repository.

### Code Quality
Throughout the development process, we will ensure that the codebase is clean, readable, and well-structured. This will include following best practices for code organization, naming conventions, and documentation to make the project maintainable and extensible.

## AI-Assisted Development
We will leverage AI coding tools like Claude Code, Codex, Copilot, and Cursor to enhance our development workflow. These tools will be used to:

1. **Accelerate Coding**: AI-powered code generation and autocompletion will help us write code more efficiently, especially for repetitive or boilerplate tasks.
2. **Improve Code Quality**: The tools will provide real-time feedback and suggestions to improve the readability, maintainability, and adherence to best practices in the codebase.
3. **Facilitate Experimentation**: The AI tools will enable us to quickly try out different implementation approaches and architectural designs, allowing for rapid iteration.
4. **Ensure Consistency**: By leveraging the AI tools' ability to generate code based on predefined templates and patterns, we can maintain consistency across the codebase and make the project more maintainable.

We will document our use of these AI coding tools in the README, highlighting how they've contributed to the development process and the overall quality of the final solution.

## Future Improvements
Given more time, we would consider the following additional enhancements:

1. **Multimodal Support**: Extend the chatbot to handle multimodal inputs, such as images or documents, and provide responses that integrate both textual and visual information.
2. **Active Learning**: Implement an active learning mechanism to continuously improve the chatbot's performance by incorporating user feedback and interactions.
3. **Personalization**: Explore ways to personalize the chatbot's responses based on user preferences, history, or other contextual factors.
4. **Advanced Retrieval Techniques**: Investigate more sophisticated retrieval approaches, such as dense passage retrieval or cross-attention mechanisms, to further enhance the quality and relevance of the chatbot's responses.

By acknowledging these areas for potential improvement, we can identify opportunities to expand the capabilities of the lead generation AI assistant in the future.

## Setup and Usage
[TODO: Provide clear instructions on how to set up and run the application.]