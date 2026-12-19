




def is_failed(state,err):
    updated_tasks = []

    task_id, instruction = next(iter(state.current_task.items()))

    
    for task in state.tasks:
    
                if task.task_id == task_id:
    
                    updated_task = task.model_copy(
                        update={
                            "status": "failed",
                            "error": "there is some problem in  agent"
                        }
                    )
    
                    updated_tasks.append(updated_task)
    
                else:
                    updated_tasks.append(task)
    return updated_tasks






def is_completed(state,res):
    updated_tasks = []

    task_id, instruction = next(iter(state.current_task.items()))

    
    for task in state.tasks:
    
                if task.task_id == task_id:
    
                    updated_task = task.model_copy(
                        update={
                            "status": "completed",
                            "result": str(res)
                        }
                    )
    
                    updated_tasks.append(updated_task)
    
                else:
                    updated_tasks.append(task)
    
    return updated_tasks


def old_result(state, task_id):

    old_results = []

    for task in state.tasks:

        if task.task_id == task_id:

            if task.depends_on:

                for depend_id in task.depends_on:

                    for t in state.tasks:

                        if t.task_id == depend_id:

                            if t.status == "completed":

                                old_results.append({
                                    "agent": t.agent,
                                    "result": t.result
                                })

                            else:
                                raise ValueError(
                                    f"Dependency task {depend_id} is not completed"
                                )

            break

    return old_results
                         
                             
                       
      