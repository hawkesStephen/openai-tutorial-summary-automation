# Prompting 

## Course description

This course on Prompting introduces learners to the art and science of crafting effective prompts to communicate with AI language models like ChatGPT. It begins with foundational concepts defining prompts and prompting, emphasizing clarity, detail, and structure composed of context, role, and expectation. Through examples, the course illustrates improving initial vague questions into detailed, role-specific, and output-focused prompts that yield more relevant AI responses. Building on these basics, the course advances into sophisticated prompt engineering techniques such as output-driven prompt design, persona assignment, use of delimiters, stepwise instructions, few-shot prompting with examples, and structuring prompts for customized GPT deployments including integration with external tools. The iterative nature of refining prompts to enhance AI output quality is underscored throughout, equipping learners with practical methods to tailor AI interactions to their specific professional needs without requiring technical expertise.

## Individual video summaries

### Introduction to Prompt Engineering (1030188354)

#### Executive summary

The video introduces prompt engineering as the practice of crafting clear and detailed prompts to effectively communicate with AI models like ChatGPT. It explains that a good prompt consists of three components: context, role, and expectation. Through examples, it shows how adding more detailed information and explicitly stating the desired output improves AI responses. The video emphasizes that anyone can learn to prompt well without technical expertise and offers a tip to use ChatGPT itself for generating useful prompts tailored to one's role.

#### Detailed summary

##### Definition of a prompt and prompting

A prompt is a question or instruction given to ChatGPT. Prompting is the art of communicating with AI models to obtain a desired output. Clarity and detail in the prompt improve the response quality. There is no need for technical degrees to prompt effectively.

Timestamps: 00:00:00.600, 00:00:18.480, 00:00:39.920

##### Analogy for effective prompting

Prompting is similar to communicating a task to a human—the more specific and thorough the communication, the better the task completion.

Timestamps: 00:00:39.920

##### Three components of a good prompt

A prompt requires context (material to be worked on), role (describing who you are and optionally the assigned role/persona for ChatGPT), and expectation (desired output from ChatGPT).

Timestamps: 00:01:00.820

##### Example 1: Improving a prompt about global market trends

Initial simple question: 'Can you help me understand the current trends in global markets?' lacks sufficient context. Adding role and context ('I’m a business analyst at Acme Co exploring global market trends') improves response relevance. Including expectation clarifies focus areas such as technology, geopolitical shifts, risks, and challenges.

Timestamps: 00:01:37.340, 00:02:00.580, 00:02:18.940, 00:02:39.560, 00:03:00.160, 00:03:19.640

##### Example 2: Improving a prompt analyzing product feedback

Starting prompt: 'Can you help me analyze the attached product feedback?' is vague. Adding role and context ('I am a Product Manager at Acme Co analyzing feedback on latest product releases') refines prompt. Including expectation to identify key themes, recurring issues, impact on satisfaction, and actionable steps creates a precise and useful prompt for ChatGPT.

Timestamps: 00:03:37.480, 00:04:01.560, 00:04:25.736, 00:04:47.516, 00:05:10.200

##### Summary and top tip

Better input yields better output in prompt engineering. If struggling, one can ask ChatGPT itself to generate top prompts tailored to their role, aiding practical application.

Timestamps: 00:05:10.200, 00:05:31.200

#### Key learning points
- Prompts are questions or instructions given to ChatGPT to elicit responses.
- Effective prompts incorporate context, role, and expectation to improve AI output.
- Clear, detailed communication with AI parallels instructing a human for better results.
- Adding specific detail about user role and desired results enhances response relevance.
- Even non-technical users can learn prompt engineering effectively.
- ChatGPT can assist in generating suitable prompts tailored to specific roles.

#### Practical applications
- Crafting prompts with explicit context to receive focused insights on complex topics.
- Using role description in prompts to tailor AI responses to professional perspectives.
- Specifying output expectations to direct AI analyses and recommendations.
- Leveraging ChatGPT to generate prompts customized for one's job function.
- Improving task efficiency by communicating tasks to AI as one would with a human colleague.

#### Important terminology

- **Prompt** (00:00:00.600): A question or instruction given to ChatGPT to elicit a response.

- **Prompting** (00:00:18.480): The art of communicating with AI models to get the desired output.

- **Context** (00:01:00.820): The material or information that the prompt is about or that the AI will work with.

- **Role** (00:01:00.820): A description of who you are and what you do, which can be assigned to both the user and ChatGPT to guide responses.

- **Expectation** (00:01:00.820): The specific desired output or result from ChatGPT specified in the prompt.

- **Prompt Engineering** (00:05:10.200): The process of crafting clear and detailed prompts to improve AI response quality.

#### Prompts and examples

##### Actual prompts

> "Can you help me understand the current trends in global markets?"

Context: Initial simple prompt lacking detailed context. [00:01:37.340]

> "I'm a business analyst at Acme Co exploring global market trends. Can you help me understand the key trends across industries and regions?"

Context: Improved prompt adding context and role. [00:02:18.940]

> "I am a business analyst at ACME CO exploring global market trends. Can you help me understand the major trends impacting global markets, focusing specifically on how technological advancements and geopolitical shifts are influencing various industries? Please highlight the key trends, assess their potential risks, and identify any challenges organizations might face in adapting their strategies to these changes."

Context: Best version of prompt adding clear expectation. [00:02:39.560]

> "Can you help me analyze the attached product feedback?"

Context: Initial prompt for product feedback analysis. [00:03:37.480]

> "I am a Product Manager at ACME Co. I'm analyzing feedback on our latest product releases. Can you help me identify common themes in the attached user feedback?"

Context: Improved prompt adding role and context. [00:04:01.560]

> "I am a Product Manager at ACME CO focused on improving our latest product release. Can you help me analyze recent user feedback to identify key themes and prioritize areas for improvement? Please highlight any reoccurring issues, assess the potential impact on user satisfaction, and suggest actionable steps we could take to address these concerns."

Context: Best version with added expectation for detailed analysis. [00:04:25.736]

##### Actual examples
- Asking ChatGPT to analyze product feedback with context and desired outcomes.
- Requesting detailed market trend insights with focus areas specified.

##### Suggested prompts
- Can you give me the top five prompts for my specific role?
- Please generate example prompts tailored to my day-to-day tasks.

#### Timestamped outline

- **00:00:00.600** — Introduction to Prompt Engineering and Definition of Prompt
  Defines prompts and prompting, emphasizing ease of use and clarity for better AI responses.

- **00:00:39.920** — Importance of Clear Communication
  Compares prompting to instructing a human for better task completion.

- **00:01:00.820** — Three-Step Framework: Context, Role, Expectation
  Explains components necessary to craft effective prompts.

- **00:01:37.340** — Example 1: Global Market Trends Prompt Improvement
  Demonstrates improving a general question by adding context, role, and expectation.

- **00:03:37.480** — Example 2: Product Feedback Analysis Prompt Improvement
  Shows how adding detailed context and expectations refines AI analysis.

- **00:05:10.200** — Summary and Final Tips
  Reiterates importance of good input for output and suggests using ChatGPT to generate role-specific prompts.

### Advanced Prompt Engineering (1030191433)

#### Executive summary

This video on advanced prompt engineering covers techniques to design precise prompts that yield targeted outputs from language models like ChatGPT. Key methods discussed include using context, role/persona, expectations, delimiters, step-by-step instructions, few-shot prompting with examples, and prompt structuring within GPT interfaces. The video emphasizes iterating prompts based on desired outputs and gives detailed guidance on applying these advanced techniques to obtain nuanced, role-specific, and well-structured responses.

#### Detailed summary

##### Introduction to Advanced Prompt Engineering

The presenter introduces advanced prompt engineering techniques building upon the basics of prompt design covered in prior videos. Advanced prompting aims to produce more precise and nuanced language model responses by refining prompt elements.

Timestamps: 00:00:01.040

##### Review of Basic Prompt Components

A good prompt contains context (information for the task), a role (persona the model takes), and expectations (how the output should be structured). These components guide the model to deliver relevant responses.

Timestamps: 00:00:31.200, 00:00:50.520, 00:01:15.367

##### Importance of Output-Focused Prompting

The video emphasizes working backwards from the desired output to carefully craft prompts. For example, asking for a detailed biography section requires more specific prompting than a general biography request.

Timestamps: 00:01:25.760, 00:01:44.140, 00:02:01.720

##### Using Persona to Target Responses

Assigning a persona to the model, such as a marketing manager, helps tailor responses to specific needs and viewpoints. For instance, summarizing perfume trends as a marketing manager yields more actionable insights than a generic summary.

Timestamps: 00:02:20.950, 00:02:41.389, 00:03:26.980

##### Delimiters in Prompts

Using delimiters like triple quotes to clearly mark input text in prompts creates logical breaks and helps the model understand which text to process, improving accuracy of tasks like translation.

Timestamps: 00:03:26.980, 00:03:51.897

##### Step-by-Step Instructions

Breaking down complex prompt tasks into explicit ordered steps guides the model through processing, editing, and translating text, resulting in better-managed outputs.

Timestamps: 00:04:14.520, 00:04:34.020, 00:04:47.120

##### Few-Shot Prompting

Providing examples within the prompt that model can emulate enhances understanding of the task. This method was demonstrated by giving summarization and translation steps along with an example summary and translation.

Timestamps: 00:04:47.120, 00:05:10.720, 00:05:27.800, 00:05:39.700

##### Using ChatGPT to Engineer Prompts

ChatGPT itself can be used to generate detailed, effective prompts for specific complex tasks, such as processing company ten K documentation.

Timestamps: 00:05:39.700, 00:05:58.180

##### Prompt Engineering Within GPTs

When creating GPTs (customized ChatGPT instances), prompts should be well-structured with clearly separated sections (e.g., context, instructions, examples) using spacing, delimiters, and markdown formatting to emphasize components and improve model compliance.

Timestamps: 00:05:58.180, 00:06:17.536, 00:06:42.696, 00:07:04.108

##### Prompting GPTs Connected to External Tools

For GPTs integrated with external tools via custom actions, it's important to include precise action names and parameters within the prompt, instructing the model how to use these inputs and outputs effectively.

Timestamps: 00:07:20.496, 00:07:45.996, 00:08:15.096, 00:08:26.736

##### Iterative Process of Prompt Engineering

Prompt engineering requires iterative refinement of expectations and prompt design. Best practices include including ample context, using delimiters, specifying process steps, providing examples, and clearly defining the desired output.

Timestamps: 00:08:26.736, 00:08:43.000

#### Key learning points
- Effective prompts combine context, role/persona, and clear expectations to guide model output.
- Working backwards from the desired output helps in crafting precise prompts.
- Using delimiters like triple quotes marks input clearly for tasks such as translation.
- Breaking complex instructions into step-by-step formats improves model performance.
- Few-shot prompting with examples guides the model toward the desired response style.
- Structuring prompts in GPTs with headers, spacing, and markdown formats enhances instruction clarity.
- Prompting GPTs that interact with external tools requires including action details within prompts.
- Prompt engineering is an iterative process focusing on refining prompts to improve outputs.

#### Practical applications
- Tailoring marketing insights by assigning accurate personas in prompts.
- Translating and editing text by using delimiters and stepwise instructions.
- Creating multi-step workflows within a single prompt for complex tasks.
- Developing knowledge base GPTs for teams with structured prompt sections.
- Integrating external APIs or tools in GPT workflows by specifying action parameters.
- Utilizing ChatGPT itself as a prompt generation assistant for complex scenarios.

#### Important terminology

- **Prompt Engineering** (00:00:31.200): The process of designing and refining the language used to query large language models to obtain high-quality and relevant outputs.

- **Context** (00:00:50.520): Background information or data provided within the prompt to ground the model in the task at hand.

- **Role (or Persona)** (00:00:50.520): The persona or character assigned to the AI model, influencing the perspective and style of its response.

- **Expectation** (00:01:15.367): Instructions about the output format and style the model should produce, such as bullet points or paragraphs.

- **Delimiters** (00:03:26.980): Symbols (like triple quotes) used to visibly mark the beginning and end of input sections in prompts.

- **Step-by-Step Instructions** (00:04:14.520): Explicit sequential commands given in a prompt to guide a complex process in discrete stages.

- **Few-Shot Prompting** (00:04:47.120): A prompting technique that includes one or more examples in the prompt to demonstrate the desired response style or format.

- **GPTs** (00:05:58.180): Customized versions or applications of the GPT model supporting specific tasks or integrated with external tools.

- **Custom Actions** (00:07:20.496): External functions or API calls integrated into GPTs that the model can invoke using defined action names and parameters.

#### Prompts and examples

##### Actual prompts

> "Write a section of a biography of the sixth President of the United States, focusing only on his first year in office."

Context: Illustrates the importance of specificity in prompts to obtain detailed output. [00:02:01.720]

> "Translate the text delimited by triple quotes to French."

Context: Shows use of delimiters to mark input text for translation. [00:03:51.897]

> "You are a marketing manager at a beauty company exploring new territories. Summarize perfume trends in India for the past three years."

Context: Assigning a role/persona to target output for specific audience needs. [00:02:41.389, 00:03:02.735]

> "You will be provided with a text delimited by triple quotes. Step 1: Read the text and provide feedback on grammar and structure. Step 2: Rewrite the text with your recommended edits. Step 3: Translate the text into French and Spanish."

Context: Step-by-step instructions for multi-phase text processing. [00:04:14.520, 00:04:34.020]

> "Summarize the text into one concise sentence. Translate that summary into French. Be not very creative. Text is delimited by triple quotes."

Context: Few-shot prompting with stepwise instructions and delimiters. [00:05:10.720, 00:05:27.800]

> "Write a prompt that processes company ten K documentation."

Context: Example of using ChatGPT to generate complex prompts. [00:05:39.700, 00:05:58.180]

> "You are a member of the HR team. User's questions should be answered using the knowledge document or web browsing. If no answer, instruct the user to reach out to HR."

Context: Structuring prompt within GPT for a specific department use. [00:06:42.696, 00:07:04.108]

> "Context: User will ask questions about the weather. Instructions: Provide weather forecast based on latitude and longitude using action name and parameter. Steps: 1) Capture latitude and longitude, 2) Return weather forecast."

Context: Prompt design for GPT integrated with external tool actions. [00:07:20.496, 00:07:45.996, 00:08:15.096]

##### Actual examples
- A targeted summary of perfume trends focusing on sustainability, ingredient insights, and key market players when the model is assigned a marketing manager persona.
- Translation of a French text delimited by triple quotes yielding precise language conversion.
- A concise single-sentence summary followed by its French translation as guided by few-shot prompting.
- A detailed prompt produced by ChatGPT for processing company ten K documents.

##### Suggested prompts
- Include ample context, role, and expectations explicitly when designing prompts.
- Use delimiters like triple quotes to separate input text clearly.
- Break down tasks into step-by-step instructions to aid model processing.
- Provide examples of desired outputs within the prompt using few-shot prompting.
- When creating GPTs, use markdown and spacing to structure prompt sections.
- Include action names and parameters clearly when working with GPTs linked to external tools.
- Iterate prompt wording and structure to improve output relevance and detail.

#### Timestamped outline

- **00:00:01.040** — Introduction to Advanced Prompt Engineering
  Overview of advanced techniques building upon basic prompt engineering concepts.

- **00:00:31.200** — Review of Basic Components: Context, Role, Expectations
  Defines essential prompt elements guiding model output.

- **00:01:25.760** — Output-Driven Prompt Design
  How specifying desired output influences prompt construction.

- **00:02:20.950** — Using Persona for Targeted Responses
  Assigning personas to tailor model output to user needs.

- **00:03:26.980** — Delimiters to Mark Input
  Using symbols like triple quotes to clearly separate input text.

- **00:04:14.520** — Step-by-Step Instructions
  Breaking complex prompts into concrete sequential steps.

- **00:04:47.120** — Few-Shot Prompting with Examples
  Providing example outputs inside prompts to guide model behavior.

- **00:05:39.700** — Using ChatGPT to Write Prompts
  Leveraging the model to generate effective prompts.

- **00:05:58.180** — Prompt Engineering Within GPTs
  Structuring prompts with markdown and sections for GPT apps.

- **00:07:20.496** — Integration with External Tools
  Including action names and parameters for APIs in prompts.

- **00:08:26.736** — Iterative Refinement of Prompts
  Continuous improvement of prompts for better outputs.

## Overall learning objectives

- Understand the definition and components of a prompt and prompting, including context, role, and expectation. [Introduction to Prompt Engineering (1030188354): 00:00:00.600, 00:01:00.820]
- Apply the principle that clear, detailed communication with AI is analogous to instructing a human for effective task completion. [Introduction to Prompt Engineering (1030188354): 00:00:39.920]
- Construct improved prompts by adding relevant user role, context, and explicit expectations to enhance AI response relevance. [Introduction to Prompt Engineering (1030188354): 00:01:37.340, 00:02:39.560, 00:03:37.480, 00:04:25.736]
- Utilize advanced prompt engineering techniques such as output-driven design, persona assignment, delimiters, stepwise instructions, and few-shot prompting. [Advanced Prompt Engineering (1030191433): 00:01:25.760, 00:02:20.950, 00:03:26.980, 00:04:14.520, 00:04:47.120]
- Structure and refine prompts iteratively for enhanced AI model performance and tailor prompts within customized GPT applications, including integration with external tools. [Advanced Prompt Engineering (1030191433): 00:05:58.180, 00:07:20.496, 00:08:26.736]
- Leverage ChatGPT to generate and optimize prompts tailored to specific roles or complex tasks. [Introduction to Prompt Engineering (1030188354): 00:05:10.200; Advanced Prompt Engineering (1030191433): 00:05:39.700]

## Key concepts shared across videos

- A good prompt combines context, role/persona, and clear expectations to guide AI outputs effectively. [Introduction to Prompt Engineering (1030188354): 00:01:00.820; Advanced Prompt Engineering (1030191433): 00:00:31.200]
- Iterative refinement and specificity of prompts improve the quality and relevance of AI responses. [Introduction to Prompt Engineering (1030188354): 00:05:10.200; Advanced Prompt Engineering (1030191433): 00:08:26.736]
- Using persona or assigned roles helps tailor AI responses to user needs and perspectives. [Introduction to Prompt Engineering (1030188354): 00:01:00.820; Advanced Prompt Engineering (1030191433): 00:02:20.950]

## Combined learning points

- Prompting is an accessible skill where clarity, detail, and structured components lead to better AI engagement; advanced techniques build on these fundamentals to tailor outputs for complex and specific applications. [Introduction to Prompt Engineering (1030188354): 00:00:00.600, 00:01:00.820, 00:05:10.200; Advanced Prompt Engineering (1030191433): 00:00:31.200, 00:08:26.736]
- Effective prompt engineering involves working backwards from the desired output, using examples and stepwise instructions, and clearly delimiting inputs to guide AI processing and generate nuanced responses. [Advanced Prompt Engineering (1030191433): 00:01:25.760, 00:03:26.980, 00:04:14.520, 00:04:47.120]
- Integration of prompts into GPT environments requires structured formatting and inclusion of external tool actions, advancing AI functionality for specialized workflows. [Advanced Prompt Engineering (1030191433): 00:05:58.180, 00:07:20.496]

## Practical applications

- Crafting detailed prompts incorporating context, role, and expectations to extract focused insights on diverse topics such as market trends or product feedback analysis. [Introduction to Prompt Engineering (1030188354): 00:01:37.340, 00:03:37.480]
- Assigning personas in prompts to obtain role-specific analyses and marketing insights tailored to professional needs. [Advanced Prompt Engineering (1030191433): 00:02:20.950]
- Employing delimiters and stepwise instructions in prompts to enhance tasks like text translation, editing, and multi-step workflows. [Advanced Prompt Engineering (1030191433): 00:03:26.980, 00:04:14.520]
- Utilizing few-shot prompting with examples to guide AI toward desired response formats and styles. [Advanced Prompt Engineering (1030191433): 00:04:47.120]
- Structuring prompts within GPTs for departmental uses or integration with external APIs and tools by specifying action parameters and instructions. [Advanced Prompt Engineering (1030191433): 00:06:42.696, 00:07:20.496]
- Leveraging ChatGPT itself to create complex, tailored prompts that optimize task efficiency and output quality. [Introduction to Prompt Engineering (1030188354): 00:05:10.200; Advanced Prompt Engineering (1030191433): 00:05:39.700]

## Important terminology

- **Prompt**: A question or instruction given to ChatGPT to elicit a response. [Introduction to Prompt Engineering (1030188354): 00:00:00.600]
- **Prompting**: The art of communicating with AI models to get the desired output. [Introduction to Prompt Engineering (1030188354): 00:00:18.480; Advanced Prompt Engineering (1030191433): 00:00:31.200]
- **Context**: The material or information that the prompt is about or that the AI will work with. [Introduction to Prompt Engineering (1030188354): 00:01:00.820; Advanced Prompt Engineering (1030191433): 00:00:50.520]
- **Role (or Persona)**: A description of who you are and what you do, which can be assigned to both the user and ChatGPT to guide responses. [Introduction to Prompt Engineering (1030188354): 00:01:00.820; Advanced Prompt Engineering (1030191433): 00:00:50.520]
- **Expectation**: The specific desired output or result from ChatGPT specified in the prompt. [Introduction to Prompt Engineering (1030188354): 00:01:00.820; Advanced Prompt Engineering (1030191433): 00:01:15.367]
- **Prompt Engineering**: The process of crafting clear and detailed prompts to improve AI response quality. [Introduction to Prompt Engineering (1030188354): 00:05:10.200; Advanced Prompt Engineering (1030191433): 00:00:31.200]
- **Delimiters**: Symbols (like triple quotes) used to visibly mark the beginning and end of input sections in prompts. [Advanced Prompt Engineering (1030191433): 00:03:26.980]
- **Step-by-Step Instructions**: Explicit sequential commands given in a prompt to guide a complex process in discrete stages. [Advanced Prompt Engineering (1030191433): 00:04:14.520]
- **Few-Shot Prompting**: A prompting technique that includes one or more examples in the prompt to demonstrate the desired response style or format. [Advanced Prompt Engineering (1030191433): 00:04:47.120]
- **GPTs**: Customized versions or applications of the GPT model supporting specific tasks or integrated with external tools. [Advanced Prompt Engineering (1030191433): 00:05:58.180]
- **Custom Actions**: External functions or API calls integrated into GPTs that the model can invoke using defined action names and parameters. [Advanced Prompt Engineering (1030191433): 00:07:20.496]

## Recommended next steps

- Practice creating prompts by clearly defining context, user role, and expected outputs in various scenarios to deepen understanding of foundational principles. [Introduction to Prompt Engineering (1030188354): 00:01:37.340, 00:03:37.480]
- Experiment with advanced prompting techniques such as using delimiters, stepwise instructions, and few-shot prompting to handle complex tasks or multi-step instructions. [Advanced Prompt Engineering (1030191433): 00:03:26.980, 00:04:47.120]
- Explore building customized GPT prompts with structured formatting and integration of external actions to extend AI capability for specific professional workflows. [Advanced Prompt Engineering (1030191433): 00:05:58.180, 00:07:20.496]
- Use ChatGPT as a creative assistant to generate and refine prompts tailored to particular roles or challenging tasks, iterating to optimize output quality. [Introduction to Prompt Engineering (1030188354): 00:05:10.200; Advanced Prompt Engineering (1030191433): 00:05:39.700]

## Connections and overlaps between videos

- Both introductory and advanced videos emphasize that a high-quality prompt includes context, role/persona, and expectation, forming the core framework for guiding AI responses. [Introduction to Prompt Engineering (1030188354): 00:01:00.820; Advanced Prompt Engineering (1030191433): 00:00:31.200]
- Iterative refinement of prompts based on output quality is recognized as essential across the course, illustrating the need to evolve prompt design through practice and feedback. [Introduction to Prompt Engineering (1030188354): 00:05:10.200; Advanced Prompt Engineering (1030191433): 00:08:26.736]
- The utility of ChatGPT itself in assisting prompt creation appears in both videos as a practical tip for enhancing prompt crafting skills. [Introduction to Prompt Engineering (1030188354): 00:05:10.200; Advanced Prompt Engineering (1030191433): 00:05:39.700]

## Final course summary

This comprehensive Prompting course equips learners with foundational and advanced skills to communicate effectively with AI language models like ChatGPT. Starting from defining basic components—context, role, expectation—it guides users through crafting clear, detailed prompts that improve AI response relevance and usefulness. Advancing further, the course introduces nuanced prompt engineering strategies including output-driven design, persona assignment, use of delimiters, sequential instructions, few-shot examples, and prompt structuring for customized GPT applications with integrated tools. Emphasizing accessibility for non-technical users, iterative refinement, and leveraging AI to generate prompts, the course prepares professionals to harness AI capabilities efficiently for diverse, complex tasks in real-world settings.
