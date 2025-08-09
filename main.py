from agents import (
    Agent, 
    Runner,
    trace,
    input_guardrail,
    GuardrailFunctionOutput,
    InputGuardrailTripwireTriggered
)
from connection import config
import chainlit as cl
import asyncio
from openai.types.responses import ResponseTextDeltaEvent
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

class StudentOutput(BaseModel):
    response: str
    isAvailable: bool

faculty = Agent(
    name = "Faculty Agent",
    instructions = "You are faculty agent. your task is to solve the students querry. If student wants to change his/her timings then you have to politely say sorry",
    output_type= StudentOutput
)

@input_guardrail
async def security_guardrail(ctx, agent, input):
    result = Runner.run_streamed(
        faculty,
        input,
        run_config = config
    )

    msg = cl.Message(content="")
    await msg.send() 

    async for event in result.stream_events():
        if event.type == 'raw_response_event' and isinstance(event.data, ResponseTextDeltaEvent):
            msg.content += event.data.delta
            # await msg.update() 
    
    msg.content = result.final_output.response
    await msg.update()

    return GuardrailFunctionOutput(
        output_info= result.final_output.response,
        tripwire_triggered= result.final_output.isAvailable
    )


student_agent = Agent(
    name = 'Student Agent',
    instructions =
        """You are a student agent.
        """,
    input_guardrails= [security_guardrail]
)

@cl.on_message
async def main(input: cl.Message):
    with trace("Exercise 1"):
        user_input = input.content

        try:
            result = await Runner.run(
                student_agent, 
                input = user_input,
                run_config=config
            )
        except InputGuardrailTripwireTriggered:
            await cl.Message(content= "I am Unable to change your timings. you can try later.").update()

                

if __name__ == "__main__":
    asyncio.run(main())