# Set up your city guide

1. **Download the ZIP.** {{ player_guide_zip }} for {{ game_city }}. Everyone on this event's game version uses the same archive, regardless of quest.
2. **Create a folder and extract the files.** In Windows File Explorer, right-click **city-guide.zip**, choose **Extract All**, and set the destination to **C:\workshop\city-guide**. Open that folder to see the Markdown files.
3. **Create the knowledge base.** In Microsoft Foundry, open **Build → Knowledge** and connect the lab's Azure AI Search resource if prompted. Select **Create a knowledge base** and give it a name.
4. **Upload the files.** Under **Knowledge sources**, select **Add sources** and choose the file upload option, not **Azure Blob Storage**. Select all the extracted **.md** files from **C:\workshop\city-guide**, not the ZIP. Create the source, then save the knowledge base.
5. **Test it in a Foundry agent.** Once indexing finishes, select **Use in an agent** on the knowledge base page and create a test agent. In its playground, check that your city guide appears under **Knowledge**. Ask **{{ player_quest_question }}**, then ask the agent to quote the passage that supports its answer. Check that the passage answers the question before moving on to your Python agent.
